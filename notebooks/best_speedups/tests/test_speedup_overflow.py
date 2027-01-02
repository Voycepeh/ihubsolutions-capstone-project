"""The sped-up Best handles cartons above ~92 L (the original Best's int64 overflow)."""
from bin_packing_3d import register_solver, solve_order

from best_speedup_solver import BestFitSolver  # path set in conftest.py


def test_best_exact_search_handles_cartons_above_92_litres():
    # 600 x 400 x 400 mm = 96 L. The original scale**3 volume constraint exceeded
    # CP-SAT's int64 bounds here and silently fell back to Fast. Reuse of
    # Fast's layout is disabled so CP-SAT must actually solve this carton.
    register_solver("best_no_reuse", BestFitSolver(reuse_incumbent=False))
    boxes = [{"Code": "XL", "Length": 600, "Width": 400, "Height": 400, "MaxWeight": 30}]
    order = {"OrderId": 1, "OrderNo": "T-1", "Items": [
        {"Code": "bulky", "Length": 590, "Width": 390, "Height": 190,
         "Weight": 5, "Quantity": 2, "VerticalRotation": 0},
    ]}

    result = solve_order(order, boxes, strategy="best_no_reuse", bin_buffer={"height": 0})

    assert result.validation.valid
    assert [box.box_code for box in result.packed_boxes] == ["XL"]
    assert result.optimality_proven
    assert result.search_status == "optimal"
    assert result.best_result_source == "best_calculation"
