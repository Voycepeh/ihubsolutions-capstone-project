"""Combine the three final runs into one table: the median of each statistic, with its range.

    python notebooks/best_speedups/solver_comparison/final_run_2026-11-24/combine_runs.py

Reads run1..run3_summary.csv, run*_per_choice.csv and run*_per_order.csv in this folder
and writes final_summary.csv and final_summary.md.
"""
import csv
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
RUNS = sorted(HERE.glob("run[0-9]_summary.csv"))
VARIANTS = ["cpsat_reuse", "gurobi_reuse", "cplex_reuse", "cpsat_solve", "gurobi_solve", "cplex_solve"]
SOLVERS = ["cpsat", "gurobi", "cplex"]
STATS = ["median_ms", "mean_ms", "p95_ms", "total_s", "not_proven", "objective_differs"]


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fmt(values, digits=1):
    mid = median(values)
    text = f"{mid:,.{digits}f}"
    if len(values) > 1 and max(values) != min(values):
        text += f" ({min(values):,.{digits}f}–{max(values):,.{digits}f})"
    return text


per_run = {}   # run -> variant -> stats
answers = {}   # run -> (variant, answer) -> mean ms
fastest = {}   # run -> solver -> orders where it was fastest (solve setting)
timeouts = {}  # run -> variant -> orders not proven within the time limit
order31 = {}   # run -> variant -> cartons chosen for order 31
orders = set()
for summary in RUNS:
    run = summary.name.split("_")[0]
    per_run[run] = {row["variant"]: row for row in read(summary)}
    orders |= {int(row["orders"]) for row in per_run[run].values()}

    order_rows = read(HERE / f"{run}_per_order.csv")
    # Only orders every solver could run (none hit a free-licence size limit).
    compared = {row["case"] for row in order_rows
                if all(row[f"{v}_status"] != "size_limit" for v in VARIANTS)}

    groups = {}
    for row in read(HERE / f"{run}_per_choice.csv"):
        if (row["case"] in compared and row["variant"].endswith("_solve")
                and row["status"] in ("INFEASIBLE", "FEASIBLE")):
            groups.setdefault((row["variant"], row["status"]), []).append(float(row["total_s"]) * 1000)
    answers[run] = {key: (sum(v) / len(v), len(v)) for key, v in groups.items()}

    timeouts[run] = {v: sorted(int(row["case"]) for row in order_rows
                               if row["case"] in compared and row[f"{v}_proven"] != "True")
                     for v in VARIANTS}
    row31 = next(row for row in order_rows if row["case"] == "31")
    order31[run] = {v: {"boxes": row31[f"{v}_boxes"], "ms": float(row31[f"{v}_runtime_ms"])} for v in VARIANTS}

    counts = dict.fromkeys(SOLVERS, 0)
    for row in order_rows:
        times = {}
        for solver in SOLVERS:
            if row[f"{solver}_solve_status"] != "ok":
                break
            times[solver] = float(row[f"{solver}_solve_runtime_ms"])
        else:
            counts[min(times, key=times.get)] += 1
    fastest[run] = counts

runs = sorted(per_run)
out_rows = []
for variant in VARIANTS:
    row = {"variant": variant, "runs": len(runs)}
    for stat in STATS:
        row[stat] = median(float(per_run[r][variant][stat]) for r in runs)
    out_rows.append(row)
with open(HERE / "final_summary.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["variant", "runs", *STATS])
    writer.writeheader()
    writer.writerows(out_rows)

lines = [
    "# Final run: CP-SAT vs Gurobi vs CPLEX (24 November 2026)",
    "",
    f"{len(runs)} full runs, back to back. Orders compared per run: {', '.join(map(str, sorted(orders)))}.",
    "Each number is the median of the runs; the range across runs is shown in brackets when they differ.",
    "",
    "| Variant | Median ms | Mean ms | P95 ms | Total s | Not proven | Cartons differ from CP-SAT |",
    "|---|---:|---:|---:|---:|---:|---:|",
]
for variant in VARIANTS:
    vals = {s: [float(per_run[r][variant][s]) for r in runs] for s in STATS}
    lines.append(f"| {variant} | {fmt(vals['median_ms'])} | {fmt(vals['mean_ms'])} | {fmt(vals['p95_ms'])} | "
                 f"{fmt(vals['total_s'])} | {fmt(vals['not_proven'], 0)} | {fmt(vals['objective_differs'], 0)} |")

lines += ["", "## Per carton combination (solve setting, build + solve)", "",
          "| Solver | Doesn't fit: mean ms | Fits: mean ms |", "|---|---:|---:|"]
for solver in SOLVERS:
    cells = []
    for answer in ("INFEASIBLE", "FEASIBLE"):
        vals = [answers[r][(f"{solver}_solve", answer)][0] for r in runs if (f"{solver}_solve", answer) in answers[r]]
        n = [answers[r][(f"{solver}_solve", answer)][1] for r in runs if (f"{solver}_solve", answer) in answers[r]]
        cells.append(f"{fmt(vals)} (~{round(median(n)):,} answers)")
    lines.append(f"| {solver} | {cells[0]} | {cells[1]} |")

lines += ["", "## Fastest solver per order (solve setting)", "", "| Solver | Orders |", "|---|---:|"]
for solver in SOLVERS:
    lines.append(f"| {solver} | {fmt([fastest[r][solver] for r in runs], 0)} |")

lines += ["", "## Orders not proven within the time limit, per run", "", "| Variant | " + " | ".join(runs) + " |",
          "|---|" + "---|" * len(runs)]
for variant in VARIANTS:
    lines.append(f"| {variant} | " + " | ".join(", ".join(map(str, timeouts[r][variant])) or "none" for r in runs) + " |")
lines += ["", "## Order 31 (6 items): cartons chosen, per run", "", "| Variant | " + " | ".join(runs) + " |",
          "|---|" + "---|" * len(runs)]
for variant in VARIANTS:
    lines.append(f"| {variant} | " + " | ".join(f"{order31[r][variant]['boxes']} ({order31[r][variant]['ms']:,.0f} ms)"
                                                for r in runs) + " |")

(HERE / "final_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))

# Numbers for the presentation builder.
numbers = {
    "runs": len(runs), "orders": sorted(orders),
    "variants": {r["variant"]: {k: r[k] for k in STATS} for r in out_rows},
    "variant_ranges": {v: {s: [min(float(per_run[r][v][s]) for r in runs), max(float(per_run[r][v][s]) for r in runs)]
                           for s in STATS} for v in VARIANTS},
    "answers": {solver: {answer: median(answers[r][(f"{solver}_solve", answer)][0] for r in runs)
                         for answer in ("INFEASIBLE", "FEASIBLE")} for solver in SOLVERS},
    "answer_counts": {solver: {answer: round(median(answers[r][(f"{solver}_solve", answer)][1] for r in runs))
                               for answer in ("INFEASIBLE", "FEASIBLE")} for solver in SOLVERS},
    "fastest": {solver: median(fastest[r][solver] for r in runs) for solver in SOLVERS},
    "timeouts": timeouts, "order31": order31,
    "production_mean_per_run": {r: {s: float(per_run[r][f"{s}_reuse"]["mean_ms"]) for s in SOLVERS} for r in runs},
}
(HERE / "final_numbers.json").write_text(json.dumps(numbers, indent=1), encoding="utf-8")
