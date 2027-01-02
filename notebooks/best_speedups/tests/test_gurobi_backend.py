"""Gurobi backend for Best (benchmark-only); skipped when gurobipy is not installed.

Small cases only, so they run under Gurobi's free restricted licence.
"""
import pytest

# ImportError, not only ModuleNotFoundError: gurobipy can be installed but fail to
# load (e.g. Windows Smart App Control blocking its DLLs).
pytest.importorskip("gurobipy", exc_type=ImportError)

# Import paths (best_speedups, solver_comparison, tests) are set in conftest.py.
from best_speedup_solver import BestFitSolver  # noqa: E402
from gurobi_backend import GurobiBestSolver  # noqa: E402
from test_best_speedups import CASES, OPTIONS, _objective, _solve  # noqa: E402


@pytest.mark.parametrize("case", sorted(CASES))
@pytest.mark.parametrize("speedups", ["none", "all"])
def test_gurobi_proves_same_cartons_as_cp_sat(case, speedups):
    boxes, items, extra = CASES[case]
    # Reuse off, so the backend solves every combination, including Fast's own.
    options = {option: speedups == "all" for option in OPTIONS}
    options["reuse_incumbent"] = False
    # Reference: CP-SAT with its speed-ups on (the all-off CP-SAT run takes ~20 s
    # on fill_cap_mix; the speed-up tests already prove both give the same answer).
    cp_sat = _solve("best_cp_sat_ref", BestFitSolver(reuse_incumbent=False), boxes, items, extra)
    gurobi = _solve("best_gurobi_test", GurobiBestSolver(**options), boxes, items, extra)

    assert gurobi.optimality_proven and cp_sat.optimality_proven
    assert gurobi.validation.valid
    assert _objective(gurobi) == _objective(cp_sat)
    assert sorted(b.box_code for b in gurobi.packed_boxes) == sorted(b.box_code for b in cp_sat.packed_boxes)


def test_gurobi_layout_is_exact_and_recorded():
    boxes, items, extra = CASES["greedy_trap"]
    solver = GurobiBestSolver(reuse_incumbent=False)
    result = _solve("best_gurobi_trace", solver, boxes, items, extra)

    assert result.best_result_source == "best_calculation"
    assert [b.box_code for b in result.packed_boxes] == ["Box8"]
    assert solver.trace and solver.trace[-1]["status"] == "FEASIBLE"
    for placement in result.placements:
        for value in (placement.position.x, placement.position.y, placement.position.z):
            assert round(value * 1000) == pytest.approx(value * 1000, abs=1e-6)
