"""Best mode with Gurobi (MILP) instead of CP-SAT as the per-choice solver.

Only the feasibility question changes. ``GurobiBestSolver`` inherits Best's
carton search from ``BestFitSolver`` unchanged (Fast incumbent, carton
combinations in objective order, first feasible combination is optimal, all
five speed-up options) and replaces ``_solve_choice`` with a MILP model:

* the same rules as the CP-SAT model: allowed orientations, carton boundaries,
  weight and fill-cap limits, pairwise 3D non-overlap;
* the "either/or" non-overlap is written with big-M constraints, the standard
  MILP form (Chen, Lee and Shen 1995), because MILP has no native disjunction;
* the speed-up options map onto linear equivalents (see ``_solve_choice``).

Positions are continuous in the MILP. After solving, exact positions are
rebuilt from the chosen separation directions (a longest-path pass on each
axis), so every placement is an exact multiple of 0.001 mm and passes the
engine's 1e-9 mm validator despite MILP tolerances.

    from gurobi_backend import GurobiBestSolver
    register_solver("best_gurobi", GurobiBestSolver())

Needs ``pip install gurobipy``. Without a full licence Gurobi runs a restricted
licence (2,000 variables and 2,000 constraints), which covers small orders
only; larger models raise ``GurobiSizeLimitError``.
"""
from __future__ import annotations

from functools import lru_cache
from math import ceil, floor
from time import perf_counter

from bin_packing_3d.models import Box, Orientation, PackedBox, PackingConfig, PackingPlan, PhysicalItem, Placement, Position
from bin_packing_3d.rules import allowed_orientations, effective_max_fill_pct, usable_dimensions
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # notebooks/best_speedups
from best_speedup_solver import BestFitSolver  # noqa: E402  (the sped-up Best this backend extends)

SCALE = 1000          # same 0.001 mm grid as the CP-SAT model
WEIGHT_SCALE = 10000  # same weight scaling as the CP-SAT model
_SIZE_LIMIT_ERROR = 10010  # Gurobi error code: model too large for the licence


class GurobiSizeLimitError(RuntimeError):
    """The model exceeds the restricted (size-limited) Gurobi licence."""


@lru_cache(maxsize=1)
def _gurobi():
    import gurobipy as gp

    env = gp.Env(empty=True)
    env.setParam("OutputFlag", 0)
    env.start()
    return gp, env


class GurobiBestSolver(BestFitSolver):
    """Best's exact carton search with Gurobi answering each "does it fit?" question."""

    name = "best_gurobi"

    def __init__(self, **options) -> None:
        super().__init__(**options)
        # One record per solved carton combination, for the E4 analysis:
        # (number of cartons, status, seconds in the solver, model size).
        self.trace: list[dict] = []

    @staticmethod
    def prepare() -> None:
        BestFitSolver.prepare()
        _gurobi()

    def solve(self, items: list[PhysicalItem], boxes: list[Box], config: PackingConfig) -> PackingPlan:
        self.trace = []
        plan = super().solve(items, boxes, config)
        if plan.metadata.get("carton_search") == "exact_cp_sat":
            plan.metadata["carton_search"] = "exact_gurobi_milp"
        plan.metadata["solver_backend"] = "gurobi"
        return plan

    def _solve_choice(
        self,
        items: list[PhysicalItem],
        choice: tuple[Box, ...],
        config: PackingConfig,
        deadline: float | None,
        hint: PackingPlan | None = None,
    ) -> tuple[PackingPlan | None, str]:
        gp, env = _gurobi()
        GRB = gp.GRB
        started = perf_counter()
        n, k = len(items), len(choice)

        dims = [usable_dimensions(box, config) for box in choice]
        cartons = [tuple(round(v * SCALE) for v in (d.length, d.width, d.height)) for d in dims]
        big = [max(c[axis] for c in cartons) for axis in range(3)]  # big-M per axis
        orientations = [
            [tuple(round(v * SCALE) for v in (o.length, o.width, o.height)) for o in allowed_orientations(item)]
            for item in items
        ]
        fitting = [
            [[o for o in orientations[i] if all(o[a] <= c[a] for a in range(3))] for c in cartons]
            for i in range(n)
        ]

        model = gp.Model(env=env)
        # Orientation choice: one binary per allowed orientation, exactly one chosen.
        orient = [[model.addVar(vtype=GRB.BINARY) for _ in orientations[i]] for i in range(n)]
        size = [
            [gp.quicksum(orient[i][r] * orientations[i][r][axis] for r in range(len(orientations[i])))
             for axis in range(3)]
            for i in range(n)
        ]
        assign = [[model.addVar(vtype=GRB.BINARY) for _ in range(k)] for _ in range(n)]
        pos = [[model.addVar(lb=0.0, ub=big[axis]) for axis in range(3)] for _ in range(n)]

        volumes = [ceil(item.volume) for item in items]  # unscaled mm^3, as in CP-SAT
        weights = [round(item.weight * WEIGHT_SCALE) for item in items]

        for i in range(n):
            model.addConstr(gp.quicksum(orient[i]) == 1)
            model.addConstr(gp.quicksum(assign[i]) == 1)
            for b in range(k):
                if self.pair_pruning and not fitting[i][b]:
                    model.addConstr(assign[i][b] == 0)
                for axis in range(3):
                    # Inside carton b when assigned to it; inside the largest carton always.
                    slack = big[axis] - cartons[b][axis]
                    model.addConstr(pos[i][axis] + size[i][axis] <= cartons[b][axis] + slack * (1 - assign[i][b]))

        fill_pct = effective_max_fill_pct(n, config)
        for b, box in enumerate(choice):
            model.addConstr(gp.quicksum(weights[i] * assign[i][b] for i in range(n)) <= round(box.max_weight * WEIGHT_SCALE))
            model.addConstr(gp.quicksum(volumes[i] * assign[i][b] for i in range(n)) * 100
                            <= floor(dims[b].volume * fill_pct))

        # Non-overlap: one binary per pair and direction (shared by all cartons).
        # sep[(i, j)][(axis, 0)] = 1 forces i before j on that axis, (axis, 1) j before i.
        sep: dict[tuple[int, int], dict[tuple[int, int], object]] = {}
        for i in range(n):
            for j in range(i + 1, n):
                usable_axes: set[int] = set()
                per_carton: list[tuple[int, list[int] | None]] = []
                for b in range(k):
                    if self.pair_pruning:
                        if not fitting[i][b] or not fitting[j][b]:
                            continue  # the pair can never share this carton
                        axes = [a for a in range(3)
                                if min(o[a] for o in fitting[i][b]) + min(o[a] for o in fitting[j][b]) <= cartons[b][a]]
                        if not axes:
                            model.addConstr(assign[i][b] + assign[j][b] <= 1)
                            continue
                    else:
                        axes = [0, 1, 2]
                    usable_axes.update(axes)
                    per_carton.append((b, axes))
                if not per_carton:
                    continue
                directions = {}
                for axis in sorted(usable_axes):
                    for side in (0, 1):
                        s = model.addVar(vtype=GRB.BINARY)
                        first, second = (i, j) if side == 0 else (j, i)
                        model.addConstr(pos[first][axis] + size[first][axis] <= pos[second][axis] + big[axis] * (1 - s))
                        directions[(axis, side)] = s
                sep[(i, j)] = directions
                for b, axes in per_carton:
                    # Sharing carton b needs a separation along one of its usable axes.
                    model.addConstr(
                        gp.quicksum(directions[(a, side)] for a in axes for side in (0, 1))
                        >= assign[i][b] + assign[j][b] - 1
                    )

        if self.carton_symmetry:
            for b in range(1, k):
                if choice[b].code == choice[b - 1].code:
                    model.addConstr(gp.quicksum(volumes[i] * assign[i][b - 1] for i in range(n))
                                    >= gp.quicksum(volumes[i] * assign[i][b] for i in range(n)))

        if self.item_symmetry:
            # Linear relaxation of CP-SAT's lex order on (carton, z, y, x): identical
            # items take non-decreasing carton indices, and z is non-decreasing
            # within one carton. Any lex-sorted packing satisfies both, so this
            # never removes the last copy of a feasible layout.
            groups: dict[tuple, list[int]] = {}
            for i, item in enumerate(items):
                s = item.source_item
                groups.setdefault((s.length, s.width, s.height, s.weight, s.vertical_rotation), []).append(i)
            carton_index = [gp.quicksum(b * assign[i][b] for b in range(k)) for i in range(n)]
            for members in groups.values():
                for first, second in zip(members, members[1:]):
                    model.addConstr(carton_index[first] <= carton_index[second])
                    model.addConstr(pos[first][2] <= pos[second][2] + big[2] * (carton_index[second] - carton_index[first]))

        if hint is not None:
            self._set_start(items, choice, hint, assign, orient, orientations, pos)

        remaining = None if deadline is None else deadline - perf_counter()
        if remaining is not None:
            if remaining <= 0:
                return None, "UNKNOWN"
            model.Params.TimeLimit = max(0.001, remaining)
        model.Params.Threads = 1 if config.deterministic else 0
        model.Params.Seed = 0
        model.Params.SolutionLimit = 1  # feasibility only: stop at the first layout
        # No objective: Gurobi only has to decide feasibility, as CP-SAT does.

        try:
            model.optimize()
        except gp.GurobiError as error:
            if error.errno == _SIZE_LIMIT_ERROR:
                raise GurobiSizeLimitError(
                    f"{model.NumVars} variables / {model.NumConstrs} constraints exceed the restricted "
                    "Gurobi licence; activate the academic licence (grbgetkey) for full-size orders"
                ) from error
            raise

        status = model.Status
        found = model.SolCount > 0
        if found:
            result = "FEASIBLE"
        elif status in (GRB.INFEASIBLE, GRB.INF_OR_UNBD):
            result = "INFEASIBLE"
        else:
            result = "UNKNOWN"
        self.trace.append({
            "cartons": ",".join(box.code for box in choice),
            "status": result,
            "solver_s": round(model.Runtime, 6),
            "total_s": round(perf_counter() - started, 6),
            "variables": model.NumVars,
            "binaries": model.NumBinVars,
            "constraints": model.NumConstrs,
        })
        if not found:
            model.dispose()
            return None, result

        plan = self._extract(items, choice, dims, cartons, assign, orient, orientations, pos, sep)
        model.dispose()
        return plan, "FEASIBLE"

    @staticmethod
    def _set_start(items, choice, hint, assign, orient, orientations, pos) -> None:
        """MIP start from Fast's layout (Gurobi's equivalent of CP-SAT AddHint)."""
        slots: dict[str, list[int]] = {}
        for b, box in enumerate(choice):
            slots.setdefault(box.code, []).append(b)
        index_of = {item.instance_id: i for i, item in enumerate(items)}
        for packed in hint.packed_boxes:
            b_hint = slots[packed.box_code].pop(0)
            for placement in packed.placements:
                i = index_of[placement.item_instance_id]
                for b, var in enumerate(assign[i]):
                    var.Start = int(b == b_hint)
                used = tuple(round(v * SCALE) for v in (placement.orientation.length, placement.orientation.width,
                                                          placement.orientation.height))
                for r, var in enumerate(orient[i]):
                    var.Start = int(orientations[i][r] == used)
                for axis, value in enumerate((placement.position.x, placement.position.y, placement.position.z)):
                    pos[i][axis].Start = round(value * SCALE)

    @staticmethod
    def _extract(items, choice, dims, cartons, assign, orient, orientations, pos, sep) -> PackingPlan:
        """Rebuild exact integer positions from the solver's separation choices."""
        n = len(items)
        carton_of = [max(range(len(choice)), key=lambda b: assign[i][b].X) for i in range(n)]
        sizes = [orientations[i][max(range(len(orient[i])), key=lambda r: orient[i][r].X)] for i in range(n)]

        # For every pair sharing a carton, keep one separation the solver chose.
        # It becomes a precedence edge first -> second on that axis.
        edges: list[list[tuple[int, int]]] = [[] for _ in range(3)]
        for (i, j), directions in sep.items():
            if carton_of[i] != carton_of[j]:
                continue
            (axis, side), _ = max(directions.items(), key=lambda entry: entry[1].X)
            edges[axis].append((i, j) if side == 0 else (j, i))

        # Longest path per axis, visiting items in order of the solver's coordinate.
        # Every edge holds in the MILP solution, so the rebuilt coordinate is never
        # above the solver's (up to tolerance) and, being an integer sum of integer
        # sizes, stays inside the carton.
        exact = [[0] * 3 for _ in range(n)]
        for axis in range(3):
            incoming: list[list[int]] = [[] for _ in range(n)]
            for first, second in edges[axis]:
                incoming[second].append(first)
            for i in sorted(range(n), key=lambda i: pos[i][axis].X):
                exact[i][axis] = max((exact[p][axis] + sizes[p][axis] for p in incoming[i]), default=0)

        packed = [PackedBox(box.code, f"carton-{b + 1}", dims[b]) for b, box in enumerate(choice)]
        for i, item in enumerate(items):
            b = carton_of[i]
            for axis in range(3):
                if exact[i][axis] + sizes[i][axis] > cartons[b][axis]:
                    raise RuntimeError("rebuilt Gurobi layout leaves the carton; tolerance issue")
            packed[b].placements.append(Placement(
                item.instance_id,
                item.code,
                packed[b].instance_id,
                Orientation(*(value / SCALE for value in sizes[i])),
                Position(*(value / SCALE for value in exact[i])),
            ))
        return PackingPlan([box for box in packed if box.placements])
