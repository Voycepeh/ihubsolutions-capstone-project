"""The py3dbp baseline is benchmark-only; skip when the library is not installed."""
import pytest

pytest.importorskip("py3dbp", exc_type=ImportError)

# Import path to ../py3dbp is set in conftest.py.
from bin_packing_3d import register_solver, solve_order  # noqa: E402
from py3dbp_solver import Py3dbpSolver  # noqa: E402


def _order(items):
    return {"OrderId": 1, "OrderNo": "T-1", "Items": items}


@pytest.fixture(autouse=True)
def py3dbp_registered():
    register_solver("py3dbp", Py3dbpSolver())


def test_baseline_produces_validated_plan_in_smallest_feasible_carton():
    boxes = [
        {"Code": "Small", "Length": 10, "Width": 10, "Height": 10, "MaxWeight": 20},
        {"Code": "Large", "Length": 20, "Width": 20, "Height": 20, "MaxWeight": 20},
    ]
    order = _order([{"Code": "A", "Length": 5, "Width": 5, "Height": 5,
                     "Weight": 1, "Quantity": 4, "VerticalRotation": 1}])

    result = solve_order(order, boxes, strategy="py3dbp", bin_buffer={"height": 0})

    assert result.validation.valid
    assert [box.box_code for box in result.packed_boxes] == ["Small"]
    assert result.metrics.packed_item_count == 4


def test_upright_only_items_keep_their_height_vertical():
    # Lying the item down would fit; upright it needs the tall carton.
    boxes = [
        {"Code": "Flat", "Length": 30, "Width": 30, "Height": 10, "MaxWeight": 20},
        {"Code": "Tall", "Length": 30, "Width": 30, "Height": 30, "MaxWeight": 20},
    ]
    order = _order([{"Code": "A", "Length": 10, "Width": 10, "Height": 25,
                     "Weight": 1, "Quantity": 1, "VerticalRotation": 0}])

    result = solve_order(order, boxes, strategy="py3dbp", bin_buffer={"height": 0})

    assert [box.box_code for box in result.packed_boxes] == ["Tall"]
    assert result.placements[0].orientation.height == 25


def test_buffer_and_fill_cap_split_order_across_cartons():
    # Seven items trigger the 70% cap: 7 x 125 = 875 > 0.7 x 1,000 usable.
    boxes = [{"Code": "B", "Length": 10, "Width": 10, "Height": 16, "MaxWeight": 20}]
    order = _order([{"Code": "A", "Length": 5, "Width": 5, "Height": 5,
                     "Weight": 1, "Quantity": 7, "VerticalRotation": 1}])

    result = solve_order(order, boxes, strategy="py3dbp", bin_buffer={"height": 6})

    assert result.validation.valid
    assert result.metrics.box_count == 2
    for box in result.packed_boxes:
        assert box.usable_dimensions.height == 10
        assert all(p.position.z + p.orientation.height <= 10 for p in box.placements)
