"""Best's speed-ups must never change the carton objective it proves."""
import pytest

from bin_packing_3d import register_solver, solve_order
from best_speedup_solver import BestFitSolver  # path set in conftest.py

OPTIONS = ("reuse_incumbent", "hint_incumbent", "carton_symmetry", "item_symmetry", "pair_pruning")

V2_BOXES = [
    {"Code": "Box2", "Length": 270, "Width": 170, "Height": 115, "MaxWeight": 20},
    {"Code": "Box4", "Length": 340, "Width": 260, "Height": 150, "MaxWeight": 20},
    {"Code": "Box5", "Length": 340, "Width": 260, "Height": 235, "MaxWeight": 20},
    {"Code": "Box6", "Length": 340, "Width": 260, "Height": 280, "MaxWeight": 20},
    {"Code": "Box8", "Length": 290, "Width": 180, "Height": 280, "MaxWeight": 20},
    {"Code": "Box9", "Length": 440, "Width": 345, "Height": 280, "MaxWeight": 20},
]


def _item(code, length, width, height, quantity=1, rotation=1, weight=1):
    return {"Code": code, "Length": length, "Width": width, "Height": height,
            "Weight": weight, "Quantity": quantity, "VerticalRotation": rotation}


CASES = {
    # Fast needs Box4 + Box8; Best proves one Box8 is enough.
    "greedy_trap": (V2_BOXES, [
        _item("188", 70, 70, 142, rotation=0), _item("232", 189, 70, 185),
        _item("9", 255, 40, 192), _item("136", 80, 80, 210, rotation=0), _item("62", 65, 65, 125),
    ], {}),
    # Many identical units: exercises the identical-item ordering.
    "identical_items": (V2_BOXES, [_item("cup", 90, 90, 100, quantity=8, rotation=0)], {}),
    # Two items that cannot share the small carton: needs two identical cartons.
    "identical_cartons": (
        [{"Code": "Small", "Length": 5, "Width": 6, "Height": 6, "MaxWeight": 20}],
        [_item("block", 5, 6, 6, quantity=2, rotation=0)],
        {"bin_buffer": {"height": 0}},
    ),
    # 200 x 200 x 100 upright pairs cannot share Box4 in any direction.
    "impossible_pair": (V2_BOXES, [_item("tile", 200, 200, 100, quantity=2, rotation=0)], {}),
    # Mixed order where the 70% fill cap applies.
    "fill_cap_mix": (V2_BOXES, [
        _item("a", 120, 80, 50, quantity=4), _item("b", 60, 60, 60, quantity=3, rotation=0),
    ], {}),
}


def _objective(result):
    return result.metrics.box_count, result.metrics.total_external_box_volume


def _solve(name, solver, boxes, items, extra):
    register_solver(name, solver, replace=True)
    return solve_order({"OrderId": 1, "Items": items}, boxes, strategy=name, max_runtime_ms=None, **extra)


@pytest.mark.parametrize("case", sorted(CASES))
@pytest.mark.parametrize("enabled", [None, *OPTIONS, "all"])
def test_speedups_preserve_proven_objective(case, enabled):
    boxes, items, extra = CASES[case]
    baseline = _solve("best_baseline", BestFitSolver(**{option: False for option in OPTIONS}), boxes, items, extra)
    options = {option: enabled in (option, "all") for option in OPTIONS}
    result = _solve("best_variant", BestFitSolver(**options), boxes, items, extra)

    assert baseline.optimality_proven and result.optimality_proven
    assert result.validation.valid
    assert _objective(result) == _objective(baseline)
    assert sorted(b.box_code for b in result.packed_boxes) == sorted(b.box_code for b in baseline.packed_boxes)


def test_reuse_incumbent_returns_fast_layout_with_proof():
    boxes, items, extra = CASES["identical_cartons"]
    result = _solve("best_reuse", BestFitSolver(), boxes, items, extra)

    assert result.best_result_source == "fast_proven_optimal"
    assert result.optimality_proven
    assert result.search_status == "optimal"


def test_impossible_pair_forces_two_cartons():
    boxes, items, extra = CASES["impossible_pair"]
    result = _solve("best_pairs", BestFitSolver(reuse_incumbent=False), boxes, items, extra)

    assert result.metrics.box_count == 1
    assert result.packed_boxes[0].box_code != "Box4"
