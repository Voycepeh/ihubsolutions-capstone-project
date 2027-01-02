"""CPLEX backend for Best (benchmark-only); skipped when CPLEX is not installed or cannot load.

Small cases only, so they run under the free CPLEX Community Edition.
"""
import pytest

pytest.importorskip("docplex", exc_type=ImportError)
pytest.importorskip("cplex", exc_type=ImportError)

# Import paths (best_speedups, solver_comparison, tests) are set in conftest.py.
from best_speedup_solver import BestFitSolver  # noqa: E402
from cplex_backend import CplexBestSolver  # noqa: E402
from test_best_speedups import CASES, OPTIONS, _objective, _solve  # noqa: E402


@pytest.mark.parametrize("case", sorted(CASES))
@pytest.mark.parametrize("speedups", ["none", "all"])
def test_cplex_proves_same_cartons_as_cp_sat(case, speedups):
    boxes, items, extra = CASES[case]
    options = {option: speedups == "all" for option in OPTIONS}
    options["reuse_incumbent"] = False  # make CPLEX solve every combination
    cp_sat = _solve("best_cp_sat_ref", BestFitSolver(reuse_incumbent=False), boxes, items, extra)
    cplex = _solve("best_cplex_test", CplexBestSolver(**options), boxes, items, extra)

    assert cplex.optimality_proven and cp_sat.optimality_proven
    assert cplex.validation.valid
    assert _objective(cplex) == _objective(cp_sat)
    assert sorted(b.box_code for b in cplex.packed_boxes) == sorted(b.box_code for b in cp_sat.packed_boxes)


def test_cplex_layout_is_exact_and_recorded():
    boxes, items, extra = CASES["greedy_trap"]
    solver = CplexBestSolver(reuse_incumbent=False)
    result = _solve("best_cplex_trace", solver, boxes, items, extra)

    assert result.best_result_source == "best_calculation"
    assert [b.box_code for b in result.packed_boxes] == ["Box8"]
    assert solver.trace and solver.trace[-1]["status"] == "FEASIBLE"
    for placement in result.placements:
        for value in (placement.position.x, placement.position.y, placement.position.z):
            assert round(value * 1000) == pytest.approx(value * 1000, abs=1e-6)
