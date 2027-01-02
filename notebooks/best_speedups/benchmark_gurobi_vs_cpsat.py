"""CP-SAT vs Gurobi as Best's per-choice solver, on the 2,000 iHub orders.

Four variants run back to back on every order, so machine load hits them equally:

    cpsat_reuse   CP-SAT, all speed-ups on (production Best)          -> E1
    gurobi_reuse  Gurobi, all speed-ups on                             -> E1
    cpsat_solve   CP-SAT, "Don't redo Fast's work" off                 -> E2
    gurobi_solve  Gurobi, "Don't redo Fast's work" off                 -> E2

E1 is the production setting; in it ~83% of orders never reach the solver.
E2 makes the solver answer every carton combination, so it measures the
solvers themselves. Every solved combination is also logged (E4: time spent
proving "doesn't fit" vs finding "fits").

    python notebooks/best_speedups/solver_comparison/benchmark_gurobi_vs_cpsat.py --limit 200
    python notebooks/best_speedups/solver_comparison/benchmark_gurobi_vs_cpsat.py --max-items 10
    python notebooks/best_speedups/solver_comparison/benchmark_gurobi_vs_cpsat.py              # full run
    python notebooks/best_speedups/solver_comparison/benchmark_gurobi_vs_cpsat.py --with-cplex # + CPLEX

Under Gurobi's restricted licence (no academic key) orders whose model is
too large are recorded as ``size_limit``; use --max-items to stay inside it.
"""
from __future__ import annotations

import argparse
import csv
import statistics
import sys
from pathlib import Path
from time import perf_counter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]  # notebooks/best_speedups/solver_comparison -> repo root
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "notebooks"), str(HERE.parent), str(HERE)]

from bin_packing_3d import register_solver, solve_order  # noqa: E402
from best_speedup_solver import BestFitSolver  # noqa: E402  (sped-up Best, ../best_speedup_solver.py)
from benchmark_best_speedups import dataset_cases  # noqa: E402
from gurobi_backend import GurobiBestSolver, GurobiSizeLimitError  # noqa: E402

try:  # CPLEX is optional: the benchmark still runs CP-SAT vs Gurobi without it.
    from cplex_backend import CplexBestSolver, CplexSizeLimitError  # noqa: E402
except ImportError:  # pragma: no cover
    CplexBestSolver = None

    class CplexSizeLimitError(RuntimeError):
        pass

SIZE_LIMIT_ERRORS = (GurobiSizeLimitError, CplexSizeLimitError)


class TracedCpSat(BestFitSolver):
    """CP-SAT Best that logs every solved carton combination like the Gurobi backend."""

    def __init__(self, **options) -> None:
        super().__init__(**options)
        self.trace: list[dict] = []

    def solve(self, items, boxes, config):
        self.trace = []
        return super().solve(items, boxes, config)

    def _solve_choice(self, items, choice, config, deadline, hint=None):
        started = perf_counter()
        plan, status = super()._solve_choice(items, choice, config, deadline, hint)
        elapsed = perf_counter() - started
        self.trace.append({"cartons": ",".join(b.code for b in choice), "status": status,
                           "solver_s": round(elapsed, 6), "total_s": round(elapsed, 6)})
        return plan, status


VARIANTS = {
    "cpsat_reuse": lambda: TracedCpSat(),
    "gurobi_reuse": lambda: GurobiBestSolver(),
    "cplex_reuse": lambda: CplexBestSolver(),
    "cpsat_solve": lambda: TracedCpSat(reuse_incumbent=False),
    "gurobi_solve": lambda: GurobiBestSolver(reuse_incumbent=False),
    "cplex_solve": lambda: CplexBestSolver(reuse_incumbent=False),
}
# Default run stays CP-SAT vs Gurobi; add CPLEX with --variants or --with-cplex.
DEFAULT_VARIANTS = ["cpsat_reuse", "gurobi_reuse", "cpsat_solve", "gurobi_solve"]


def run(cases, arguments_for, variants):
    solvers = {name: VARIANTS[name]() for name in variants}
    for name, solver in solvers.items():
        register_solver(name, solver, replace=True)
    rows, choices = [], []
    for index, (label, order, boxes) in enumerate(cases, start=1):
        items = sum(int(item.get("Quantity", 1)) for item in order["Items"])
        row = {"case": label, "items": items}
        for name, solver in solvers.items():
            try:
                result = solve_order(order, boxes, strategy=name, **arguments_for(label))
            except SIZE_LIMIT_ERRORS:
                row.update({f"{name}_{k}": v for k, v in
                            {"status": "size_limit", "boxes": "", "cartons": "", "volume": "",
                             "runtime_ms": "", "proven": "", "source": ""}.items()})
                continue
            row.update({
                f"{name}_status": "ok",
                f"{name}_boxes": ",".join(sorted(b.box_code for b in result.packed_boxes)),
                f"{name}_cartons": result.metrics.box_count,
                f"{name}_volume": result.metrics.total_external_box_volume,
                f"{name}_runtime_ms": round(result.runtime_ms, 3),
                f"{name}_proven": result.optimality_proven,
                f"{name}_source": result.best_result_source,
            })
            for record in solver.trace:
                choices.append({"case": label, "items": items, "variant": name, **record})
        rows.append(row)
        if index % 100 == 0 or len(cases) <= 100:
            print(f"... {index}/{len(cases)} order {label}", flush=True)
    return rows, choices


def _p(values, q):
    ordered = sorted(values)
    return ordered[max(0, min(len(ordered) - 1, round(q * len(ordered)) - 1))]


def summarize(rows, choices, variants):
    solvers = sorted({v.split("_")[0] for v in variants}, key=["cpsat", "gurobi", "cplex"].index)
    names = {"cpsat": "CP-SAT", "gurobi": "Gurobi", "cplex": "CPLEX"}
    lines = [f"# {' vs '.join(names[s] for s in solvers)} inside Best", "", f"Orders: {len(rows)} (5 s Best budget, 1 thread, seed 0)", ""]
    # Compare only orders every variant could run (restricted licence skips some).
    common = [r for r in rows if all(r[f"{v}_status"] == "ok" for v in variants)]
    skipped = len(rows) - len(common)
    if skipped:
        lines += [f"Skipped {skipped} orders too large for a free solver licence (Gurobi restricted / CPLEX Community) "
                  f"(compared on the remaining {len(common)}).", ""]
    lines += ["| Variant | Median ms | Mean ms | P95 ms | Max ms | Total s | Not proven | Cartons differ from CP-SAT |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    summary = []
    for v in variants:
        if not common:
            break
        times = [float(r[f"{v}_runtime_ms"]) for r in common]
        reference = "cpsat_reuse" if v.endswith("reuse") else "cpsat_solve"
        differs = sum(
            r[f"{v}_proven"] and r[f"{reference}_proven"]
            and (r[f"{v}_cartons"], r[f"{v}_volume"]) != (r[f"{reference}_cartons"], r[f"{reference}_volume"])
            for r in common
        )
        record = {"variant": v, "orders": len(common),
                  "median_ms": round(statistics.median(times), 2), "mean_ms": round(statistics.mean(times), 2),
                  "p95_ms": round(_p(times, 0.95), 2), "max_ms": round(max(times), 2),
                  "total_s": round(sum(times) / 1000, 2),
                  "not_proven": sum(not r[f"{v}_proven"] for r in common), "objective_differs": differs}
        summary.append(record)
        lines.append(f"| {v} | {record['median_ms']} | {record['mean_ms']} | {record['p95_ms']} | {record['max_ms']} | "
                     f"{record['total_s']} | {record['not_proven']} | {differs} |")

    # E4: where the solver time goes, per answer type (solve variants only).
    kept = {r["case"] for r in common}
    lines += ["", "## Per carton combination (E4, \"Don't redo Fast's work\" off)", "",
              "| Variant | Answer | Combinations | Median ms | Mean ms | Total s |", "|---|---|---:|---:|---:|---:|"]
    for v in variants:
        if not v.endswith("solve"):
            continue
        for answer in ("INFEASIBLE", "FEASIBLE", "UNKNOWN"):
            # total_s = model build + solve, the same span for both solvers.
            times = [c["total_s"] * 1000 for c in choices if c["variant"] == v and c["status"] == answer and c["case"] in kept]
            if times:
                lines.append(f"| {v} | {answer.lower()} | {len(times)} | {statistics.median(times):,.2f} | "
                             f"{statistics.mean(times):,.2f} | {sum(times) / 1000:,.2f} |")
    return summary, lines


def write(rows, choices, summary, lines, prefix, out_dir=HERE):
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, data in ((f"{prefix}_per_order.csv", rows), (f"{prefix}_per_choice.csv", choices),
                       (f"{prefix}_summary.csv", summary)):
        if not data:
            continue
        fields = list(dict.fromkeys(key for record in data for key in record))
        with (out_dir / name).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(data)
    (out_dir / f"{prefix}_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, default=ROOT / "data" / "raw" / "data_samples_v2.json")
    parser.add_argument("--limit", type=int, help="only the first N orders")
    parser.add_argument("--max-items", type=int, help="only orders with at most N physical items")
    parser.add_argument("--variants", default=",".join(DEFAULT_VARIANTS))
    parser.add_argument("--with-cplex", action="store_true", help="run all six variants, CPLEX included")
    parser.add_argument("--prefix", default="gurobi_vs_cpsat")
    parser.add_argument("--out-dir", type=Path, default=HERE, help="folder for the result files")
    args = parser.parse_args()

    variants = list(VARIANTS) if args.with_cplex else [v.strip() for v in args.variants.split(",")]
    if any(v.startswith("cplex") for v in variants):
        if CplexBestSolver is None:
            parser.error("CPLEX variants need: pip install cplex docplex")
        CplexBestSolver.prepare()
    cases, arguments_for = dataset_cases(args.dataset)
    if args.max_items:
        cases = [c for c in cases if sum(int(i.get("Quantity", 1)) for i in c[1]["Items"]) <= args.max_items]
    if args.limit:
        cases = cases[:args.limit]
    GurobiBestSolver.prepare()
    rows, choices = run(cases, arguments_for, variants)
    summary, lines = summarize(rows, choices, variants)
    write(rows, choices, summary, lines, args.prefix, args.out_dir)


if __name__ == "__main__":
    main()
