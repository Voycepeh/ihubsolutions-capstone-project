"""Integration checks for the demo HTTP API and the frozen packing engine."""
from copy import deepcopy
from fastapi.testclient import TestClient
from deployment.app import app

client = TestClient(app)
EXAMPLE = {
    "items": [{"Code": "SKU-A", "Length": 120, "Width": 80, "Height": 50, "Weight": 0.5, "Quantity": 4, "VerticalRotation": 1}],
    "boxes": [{"Code": "S", "Length": 220, "Width": 170, "Height": 115, "MaxWeight": 20}],
    "config": {"mode": "fast", "max_runtime_ms": 1000},
}


def test_site_and_openapi():
    assert client.get("/").status_code == 200
    assert client.get("/assets/app.js").status_code == 200
    assert client.get("/health").json() == {"status": "ok"}
    assert "/pack" in client.get("/openapi.json").json()["paths"]


def test_both_modes_return_valid_real_placements():
    counts = {}
    for mode in ("fast", "best"):
        request = deepcopy(EXAMPLE)
        request["config"]["mode"] = mode
        response = client.post("/pack", json=request)
        assert response.status_code == 200, response.text
        result = response.json()["result"]
        assert result["validation"]["valid"]
        assert result["metrics"]["packed_item_count"] == 4
        assert result["metrics"]["unpacked_item_count"] == 0
        assert sum(len(b["placements"]) for b in result["packed_boxes"]) == 4
        counts[mode] = result["metrics"]["box_count"]
    assert counts["best"] <= counts["fast"]


def test_impossible_item_and_invalid_config():
    request = deepcopy(EXAMPLE)
    request["items"][0]["Length"] = 1000
    assert client.post("/pack", json=request).status_code == 422
    request = deepcopy(EXAMPLE)
    request["config"]["max_runtime_ms"] = 6000
    assert client.post("/pack", json=request).status_code == 422
    request = deepcopy(EXAMPLE)
    request["items"][0]["Quantity"] = 25
    assert client.post("/pack", json=request).status_code == 422


def test_physical_quantity_limit_and_missing_fields():
    request = deepcopy(EXAMPLE)
    request["items"] = [dict(request["items"][0], Quantity=13), dict(request["items"][0], Code="SKU-B", Quantity=12)]
    assert client.post("/pack", json=request).status_code == 422
    request = deepcopy(EXAMPLE)
    del request["boxes"][0]["MaxWeight"]
    assert client.post("/pack", json=request).status_code == 422


def test_request_body_limit():
    response = client.post("/pack", content=b" " * 33_000, headers={"Content-Type": "application/json"})
    assert response.status_code == 413


def test_seeded_playground_example_uses_actual_cartons_and_best_saves_one():
    """The exact browser seed should illustrate the benefit against the same rules."""
    import json
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    js = (root / "deployment/web/app.js").read_text()
    items = json.loads(re.search(r"const initialItems = (\[.*?\]);", js, re.S).group(1))
    boxes = json.loads(re.search(r"const initialBoxes = (\[.*?\]);", js, re.S).group(1))
    catalogue = json.loads((root / "data/raw/data_samples_v2.json").read_text())[0]["input"]["Bins"]["BinsList"]
    assert boxes == [b for b in catalogue if b["Code"] in ("Box2", "Box4")]
    assert sum(i["Quantity"] for i in items) == 9
    outcomes = {}
    for mode in ("fast", "best"):
        response = client.post("/pack", json={"items": items, "boxes": boxes, "config": {"mode": mode}})
        assert response.status_code == 200, response.text
        result = response.json()["result"]
        assert result["validation"]["valid"]
        assert result["metrics"]["packed_item_count"] == 9
        assert result["metrics"]["unpacked_item_count"] == 0
        outcomes[mode] = result
    assert outcomes["fast"]["metrics"]["box_count"] == 3
    assert outcomes["best"]["metrics"]["box_count"] == 2
    assert outcomes["best"]["optimality_proven"]
