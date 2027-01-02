"""Best mode with IBM CPLEX (MILP) instead of CP-SAT as the per-choice solver.

The model is the same MILP as ``gurobi_backend.py``, constraint for constraint,
so CPLEX vs Gurobi compares the solvers, not the formulations:

* binaries for orientation, carton assignment and pairwise separation direction;
* continuous x / y / z positions;
* big-M carton walls and non-overlap, linear weight and fill-cap limits;
* the same speed-up options (pruning, carton/item symmetry, MIP start);
* no objective: stop at the first layout (solution limit 1).

Exact positions are rebuilt from the chosen separation directions after
solving, exactly as in the Gurobi backend.

    from cplex_backend import CplexBestSolver
    register_solver("best_cplex", CplexBestSolver())

Needs ``pip install cplex docplex``. The pip package is the free Community
Edition: at most 1,000 variables and 1,000 constraints per model, which
covers orders up to about 16 items here; larger models raise
``CplexSizeLimitError``. The full academic edition (IBM Academic Initiative)
has no limit.
"""
from __future__ import annotations

from math import ceil, floor
from time import perf_counter

from bin_packing_3d.models import Box, Orientation, PackedBox, PackingConfig, PackingPlan, PhysicalItem, Placement, Position
from bin_packing_3d.rules import allowed_orientations, effective_max_fill_pct, usable_dimensions
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # notebooks/best_speedups
from best_speedup_solver import BestFitSolver  # noqa: E402  (the sped-up Best this backend extends)

SCALE = 1000          # same 0.001 mm grid as the CP-SAT and Gurobi models
WEIGHT_SCALE = 10000
_INFEASIBLE_CODES = {103, 119}  # integer infeasible; infeasible or unbounded


class CplexSizeLimitError(RuntimeError):
    """The model exceeds the CPLEX Community Edition size limits."""


def _is_size_limit(error: Exception) -> bool:
    text = str(error)
    return type(error).__name__ == "DOcplexLimitsExceeded" or "1016" in text or "size limits" in text.lower()


class CplexBestSolver(BestFitSolver):
    """Best's exact carton search with CPLEX answering each "does it fit?" question."""

    name = "best_cplex"

    def __init__(self, **options) -> None:
        super().__init__(**options)
        self.trace: list[dict] = []

    @staticmethod
    def prepare() -> None:
        BestFitSolver.prepare()
        from docplex.mp.model import Model  # noqa: F401  (load outside the timed solve)

    def solve(self, items: list[PhysicalItem], boxes: list[Box], config: PackingConfig) -> PackingPlan:
        self.trace = []
        plan = super().solve(items, boxes, config)
        if plan.metadata.get("carton_search") == "exact_cp_sat":
            plan.metadata["carton_search"] = "exact_cplex_milp"
        plan.metadata["solver_backend"] = "cplex"
        return plan

    def _solve_choice(
        self,
        items: list[PhysicalItem],
        choice: tuple[Box, ...],
        config: PackingConfig,
        deadline: float | None,
        hint: PackingPlan | None = None,
    ) -> tuple[PackingPlan | None, str]:
        from docplex.mp.model import Model
        from docplex.mp.solution import SolveSolution

        started = perf_counter()
        n, k = len(items), len(choice)
        dims = [usable_dimensions(box, config) for box in choice]
        cartons = [tuple(round(v * SCALE) for v in (d.length, d.width, d.height)) for d in dims]
        big = [max(c[axis] for c in cartons) for axis in range(3)]
        orientations = [
            [tuple(round(v * SCALE) for v in (o.length, o.width, o.height)) for o in allowed_orientations(item)]
            for item in items
        ]
        fitting = [
            [[o for o in orientations[i] if all(o[a] <= c[a] for a in range(3))] for c in cartons]
            for i in range(n)
        ]

        mdl = Model(checker="off")
        constraints = []
        orient = [mdl.binary_var_list(len(orientations[i])) for i in range(n)]
        size = [
            [mdl.sum(orient[i][r] * orientations[i][r][axis] for r in range(len(orientations[i]))) for axis in range(3)]
            for i in range(n)
        ]
        assign = [mdl.binary_var_list(k) for _ in range(n)]
        pos = [[mdl.continuous_var(lb=0, ub=big[axis]) for axis in range(3)] for _ in range(n)]
        volumes = [ceil(item.volume) for item in items]
        weights = [round(item.weight * WEIGHT_SCALE) for item in items]

        for i in range(n):
            constraints.append(mdl.sum(orient[i]) == 1)
            constraints.append(mdl.sum(assign[i]) == 1)
            for b in range(k):
                if self.pair_pruning and not fitting[i][b]:
                    constraints.append(assign[i][b] == 0)
                for axis in range(3):
                    slack = big[axis] - cartons[b][axis]
                    constraints.append(pos[i][axis] + size[i][axis] <= cartons[b][axis] + slack * (1 - assign[i][b]))

        fill_pct = effective_max_fill_pct(n, config)
        for b, box in enumerate(choice):
            constraints.append(mdl.sum(weights[i] * assign[i][b] for i in range(n)) <= round(box.max_weight * WEIGHT_SCALE))
            constraints.append(mdl.sum(volumes[i] * assign[i][b] for i in range(n)) * 100 <= floor(dims[b].volume * fill_pct))

        sep: dict[tuple[int, int], dict[tuple[int, int], object]] = {}
        for i in range(n):
            for j in range(i + 1, n):
                usable_axes: set[int] = set()
                per_carton: list[tuple[int, list[int]]] = []
                for b in range(k):
                    if self.pair_pruning:
                        if not fitting[i][b] or not fitting[j][b]:
                            continue
                        axes = [a for a in range(3)
                                if min(o[a] for o in fitting[i][b]) + min(o[a] for o in fitting[j][b]) <= cartons[b][a]]
                        if not axes:
                            constraints.append(assign[i][b] + assign[j][b] <= 1)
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
                        s = mdl.binary_var()
                        first, second = (i, j) if side == 0 else (j, i)
                        constraints.append(pos[first][axis] + size[first][axis] <= pos[second][axis] + big[axis] * (1 - s))
                        directions[(axis, side)] = s
                sep[(i, j)] = directions
                for b, axes in per_carton:
                    constraints.append(mdl.sum(directions[(a, side)] for a in axes for side in (0, 1))
                                       >= assign[i][b] + assign[j][b] - 1)

        if self.carton_symmetry:
            for b in range(1, k):
                if choice[b].code == choice[b - 1].code:
                    constraints.append(mdl.sum(volumes[i] * assign[i][b - 1] for i in range(n))
                                       >= mdl.sum(volumes[i] * assign[i][b] for i in range(n)))

        if self.item_symmetry:
            groups: dict[tuple, list[int]] = {}
            for i, item in enumerate(items):
                s = item.source_item
                groups.setdefault((s.length, s.width, s.height, s.weight, s.vertical_rotation), []).append(i)
            carton_index = [mdl.sum(b * assign[i][b] for b in range(k)) for i in range(n)]
            for members in groups.values():
                for first, second in zip(members, members[1:]):
                    constraints.append(carton_index[first] <= carton_index[second])
                    constraints.append(pos[first][2] <= pos[second][2] + big[2] * (carton_index[second] - carton_index[first]))

        mdl.add_constraints(constraints)

        if hint is not None:
            start = self._start_values(items, choice, hint, assign, orient, orientations, pos)
            mdl.add_mip_start(SolveSolution(mdl, start))

        remaining = None if deadline is None else deadline - perf_counter()
        if remaining is not None:
            if remaining <= 0:
                mdl.end()
                return None, "UNKNOWN"
            mdl.parameters.timelimit = max(0.001, remaining)
        mdl.parameters.threads = 1 if config.deterministic else 0
        mdl.parameters.randomseed = 0
        mdl.parameters.mip.limits.solutions = 1  # feasibility only: stop at the first layout

        try:
            solution = mdl.solve(log_output=False)
        except Exception as error:  # docplex raises its own exception types
            if _is_size_limit(error):
                size_text = f"{mdl.number_of_variables} variables / {mdl.number_of_constraints} constraints"
                mdl.end()
                raise CplexSizeLimitError(
                    f"{size_text} exceed the CPLEX Community Edition (1,000 / 1,000); "
                    "install the academic edition for full-size orders"
                ) from error
            mdl.end()
            raise

        details = mdl.solve_details
        if solution is not None:
            result = "FEASIBLE"
        elif details.status_code in _INFEASIBLE_CODES:
            result = "INFEASIBLE"
        else:
            result = "UNKNOWN"
        self.trace.append({
            "cartons": ",".join(box.code for box in choice),
            "status": result,
            "solver_s": round(details.time, 6),
            "total_s": round(perf_counter() - started, 6),
            "variables": mdl.number_of_variables,
            "binaries": mdl.number_of_binary_variables,
            "constraints": mdl.number_of_constraints,
        })
        if solution is None:
            mdl.end()
            return None, result

        plan = self._extract(items, choice, dims, cartons, solution, assign, orient, orientations, pos, sep)
        mdl.end()
        return plan, "FEASIBLE"

    @staticmethod
    def _start_values(items, choice, hint, assign, orient, orientations, pos) -> dict:
        """MIP start from Fast's layout (CPLEX's equivalent of CP-SAT AddHint)."""
        values = {}
        slots: dict[str, list[int]] = {}
        for b, box in enumerate(choice):
            slots.setdefault(box.code, []).append(b)
        index_of = {item.instance_id: i for i, item in enumerate(items)}
        for packed in hint.packed_boxes:
            b_hint = slots[packed.box_code].pop(0)
            for placement in packed.placements:
                i = index_of[placement.item_instance_id]
                for b, var in enumerate(assign[i]):
                    values[var] = int(b == b_hint)
                used = tuple(round(v * SCALE) for v in (placement.orientation.length, placement.orientation.width,
                                                          placement.orientation.height))
                for r, var in enumerate(orient[i]):
                    values[var] = int(orientations[i][r] == used)
                for axis, value in enumerate((placement.position.x, placement.position.y, placement.position.z)):
                    values[pos[i][axis]] = round(value * SCALE)
        return values

    @staticmethod
    def _extract(items, choice, dims, cartons, solution, assign, orient, orientations, pos, sep) -> PackingPlan:
        """Rebuild exact integer positions from the solver's separation choices."""
        value = solution.get_value
        n = len(items)
        carton_of = [max(range(len(choice)), key=lambda b: value(assign[i][b])) for i in range(n)]
        sizes = [orientations[i][max(range(len(orient[i])), key=lambda r: value(orient[i][r]))] for i in range(n)]

        edges: list[list[tuple[int, int]]] = [[] for _ in range(3)]
        for (i, j), directions in sep.items():
            if carton_of[i] != carton_of[j]:
                continue
            (axis, side), _ = max(directions.items(), key=lambda entry: value(entry[1]))
            edges[axis].append((i, j) if side == 0 else (j, i))

        exact = [[0] * 3 for _ in range(n)]
        for axis in range(3):
            incoming: list[list[int]] = [[] for _ in range(n)]
            for first, second in edges[axis]:
                incoming[second].append(first)
            for i in sorted(range(n), key=lambda i: value(pos[i][axis])):
                exact[i][axis] = max((exact[p][axis] + sizes[p][axis] for p in incoming[i]), default=0)

        packed = [PackedBox(box.code, f"carton-{b + 1}", dims[b]) for b, box in enumerate(choice)]
        for i, item in enumerate(items):
            b = carton_of[i]
            for axis in range(3):
                if exact[i][axis] + sizes[i][axis] > cartons[b][axis]:
                    raise RuntimeError("rebuilt CPLEX layout leaves the carton; tolerance issue")
            packed[b].placements.append(Placement(
                item.instance_id,
                item.code,
                packed[b].instance_id,
                Orientation(*(v / SCALE for v in sizes[i])),
                Position(*(v / SCALE for v in exact[i])),
            ))
        return PackingPlan([box for box in packed if box.placements])
