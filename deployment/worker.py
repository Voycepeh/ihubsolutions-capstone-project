"""Isolated adapter from validated demo input to the frozen public Python API."""
import json
import sys

from bin_packing_3d import solve_order
from bin_packing_3d.models import PackingError


def main():
    payload = json.load(sys.stdin)
    try:
        result = solve_order(
            order={"OrderId": "DEMO", "OrderNo": "DEMO", "Items": payload["items"]},
            boxes=payload["boxes"], **payload["config"], deterministic=True,
            logs=False, visualize=False,
        )
        print(json.dumps({"result": result.to_dict()}, allow_nan=False))
    except (PackingError, ValueError) as exc:
        print(json.dumps({"error": str(exc)}))


if __name__ == "__main__":
    main()
