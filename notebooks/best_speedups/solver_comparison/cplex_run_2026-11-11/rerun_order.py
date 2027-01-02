"""Rerun single orders of the three-way benchmark and rebuild the summary.

Used once: the PC went to sleep for 4 h 43 min during order 1264's CPLEX
solve (Windows Power-Troubleshooter log, 11 Nov 2026 08:53-13:36 UTC), so
that order's timing was replaced by a clean rerun of all six variants.

    python notebooks/best_speedups/solver_comparison/cplex_run_2026-11-11/rerun_order.py 1264
"""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import benchmark_gurobi_vs_cpsat as bench  # noqa: E402

PREFIX = "three_way"


def _read(name):
    with (HERE / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _typed(rows):
    """CSV gives strings; the summary needs numbers and booleans back."""
    for row in rows:
        for key, value in list(row.items()):
            if value in ("True", "False"):
                row[key] = value == "True"
            elif key.endswith(("runtime_ms", "_s")) and value not in ("", None):
                row[key] = float(value)
    return rows


def main(order_ids):
    variants = list(bench.VARIANTS)
    bench.GurobiBestSolver.prepare()
    bench.CplexBestSolver.prepare()
    cases, arguments_for = bench.dataset_cases(bench.ROOT / "data" / "raw" / "data_samples_v2.json")
    chosen = [case for case in cases if case[0] in order_ids]
    new_rows, new_choices = bench.run(chosen, arguments_for, variants)

    rows = [r for r in _read(f"{PREFIX}_per_order.csv") if r["case"] not in order_ids]
    choices = [c for c in _read(f"{PREFIX}_per_choice.csv") if c["case"] not in order_ids]
    rows += [{k: str(v) for k, v in r.items()} for r in new_rows]
    choices += [{k: str(v) for k, v in c.items()} for c in new_choices]
    rows.sort(key=lambda r: int(r["case"]))
    choices.sort(key=lambda c: int(c["case"]))

    rows, choices = _typed(rows), _typed(choices)
    summary, lines = bench.summarize(rows, choices, variants)
    lines += ["", f"Order(s) {', '.join(sorted(order_ids))} rerun on their own after the PC slept during the "
              "original measurement (see README)."]
    bench.write(rows, choices, summary, lines, PREFIX, HERE)


if __name__ == "__main__":
    main(set(sys.argv[1:]))
