"""Show how the int64 overflow in Best's fill constraint appears, with and without the fix.

Runs the delivered Best (src/bin_packing_3d) and the same search with only the
overflow fix (best_speedup_solver.py, all five speed-ups off) on:

* every order in the 2,000-order dataset that Best left unproven, and the next
  largest order by item volume as a control;
* synthetic cartons just below and above the carton limits.

Usage, from the repository root:  python notebooks/best_speedups/overflow_check/check_overflow.py
Each order runs three times with the normal five-second budget. The six affected
orders also run once with 30 seconds, to separate a slow proof from a missing one.
Runs are sequential on purpose: a busy PC can push some proofs past five seconds.
Writes orders.csv, cartons.csv and versions.txt next to this file. Takes about one minute.
"""
from __future__ import annotations

import csv
import json
import platform
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "src"), str(HERE.parent)]

import ortools  # noqa: E402
from ortools.sat.python import cp_model  # noqa: E402
from bin_packing_3d import register_solver, solve_order  # noqa: E402
from best_speedup_solver import BestFitSolver  # noqa: E402

ORDERS = (94, 821, 900, 1116, 1229, 1245, 1455, 1379)  # 1379 = control, largest unaffected order
OFF = dict(reuse_incumbent=False, hint_incumbent=False, carton_symmetry=False, item_symmetry=False, pair_pruning=False)
VARIANTS = (("delivered", {"mode": "best"}), ("overflow fix only", {"strategy": "overflow_fix_only"}))
register_solver("overflow_fix_only", BestFitSolver(**OFF), replace=True)

last_status = ""
_solve = cp_model.CpSolver.Solve


def _recording_solve(self, model, *args, **kwargs):
    """Keep CP-SAT's own status, which Best reports only as time_limit."""
    global last_status
    status = _solve(self, model, *args, **kwargs)
    last_status = self.StatusName(status)
    return status


cp_model.CpSolver.Solve = _recording_solve


def run(order, boxes, kwargs):
    global last_status
    last_status = ""
    try:
        plan = solve_order(order, boxes, **kwargs)
    except TypeError as error:
        return {"cartons": "", "best_status": "TypeError", "proven": False, "cp_sat_status": last_status,
                "runtime_ms": "", "error": str(error).splitlines()[0]}
    return {"cartons": " + ".join(sorted(b.box_code for b in plan.packed_boxes)), "best_status": plan.search_status,
            "proven": plan.optimality_proven, "cp_sat_status": last_status, "runtime_ms": round(plan.runtime_ms, 1), "error": ""}


def write(name, rows):
    with open(HERE / name, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(*row.values(), sep=" | ")


def main():
    records = json.loads((ROOT / "data/raw/data_samples_v2.json").read_text(encoding="utf-8"))
    if not isinstance(records, list):
        records = next(v for v in records.values() if isinstance(v, list))
    rows = []
    for number in ORDERS:
        order = records[number - 1]["input"]
        items = order["Items"]["ItemsList"] if isinstance(order["Items"], dict) else order["Items"]
        litres = sum(i["Length"] * i["Width"] * i["Height"] * i["Quantity"] for i in items) / 1e6
        plans = [(variant, 5000, repeat, kwargs) for repeat in (1, 2, 3) for variant, kwargs in VARIANTS]
        if litres > 46:
            plans.append(("overflow fix only", 30000, 1, VARIANTS[1][1]))
        for variant, budget, repeat, kwargs in plans:
            rows.append({"order": number, "item_volume_l": round(litres, 1), "variant": variant, "budget_ms": budget, "run": repeat,
                         **run(order, order["Bins"], {**kwargs, "max_runtime_ms": budget})})
    write("orders.csv", rows)

    rows = []
    # usable L, W, H (mm) and units; more than six units applies the 70% fill rule
    for length, width, height, units in ((500, 400, 450, 2), (500, 400, 465, 2), (600, 400, 400, 2), (500, 400, 650, 8), (500, 400, 670, 8)):
        order = {"OrderId": 1, "Items": [{"Code": "A", "Length": 100, "Width": 100, "Height": 100, "Weight": 1,
                                         "Quantity": units, "VerticalRotation": 0}]}
        boxes = [{"Code": "TEST", "Length": length, "Width": width, "Height": height + 6, "MaxWeight": 50}]
        for variant, kwargs in VARIANTS:
            rows.append({"usable_volume_l": length * width * height / 1e6, "units": units, "fill_limit_pct": 100 if units <= 6 else 70,
                         "variant": variant, **run(order, boxes, kwargs)})
    write("cartons.csv", rows)
    (HERE / "versions.txt").write_text(
        f"Run date: {date.today()}\nPython: {platform.python_version()}\nOR-Tools: {ortools.__version__}\nOS: {platform.system()} {platform.release()}\n", encoding="utf-8")


if __name__ == "__main__":
    main()