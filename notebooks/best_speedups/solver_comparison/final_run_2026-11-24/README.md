# Final run: CP-SAT vs Gurobi vs CPLEX (24 November 2026)

Three full runs of the three-way benchmark, back to back, PC kept awake. Every number in the report and slides is the **median of the three runs**.

```powershell
python notebooks/best_speedups/solver_comparison/benchmark_gurobi_vs_cpsat.py --with-cplex --prefix run1 --out-dir notebooks/best_speedups/solver_comparison/final_run_2026-11-24
# ... run2, run3 the same way
python notebooks/best_speedups/solver_comparison/final_run_2026-11-24/combine_runs.py
python notebooks/best_speedups/presentation/build_solver_deck.py
```

| File | Contents |
|---|---|
| `run1..3_*` | Raw results of each run (summary, per order, per carton combination, console log) |
| `run_log.txt`, `versions.txt` | Run times (11, 13, 18 min) and software versions |
| `combine_runs.py` | Combines the runs → `final_summary.md/.csv` and `final_numbers.json` |
| `final_summary.md` | **The result tables** (medians, with the range across runs) |

The slides, `5005B\CP-SAT_vs_Gurobi_vs_CPLEX_final.pptx`, are built from `final_numbers.json` by `../../presentation/build_solver_deck.py`.

## Results (1,889 orders, median of 3 runs)

| | CP-SAT | Gurobi | CPLEX |
|---|---:|---:|---:|
| Production mean per order | **21.8 ms** | 44.3 ms | 46.6 ms |
| Production P95 | **111 ms** | 173 ms | 187 ms |
| “Doesn't fit” proof, mean | **11.9 ms** | 44.2 ms | 47.3 ms |
| “Fits” layout, mean | 39.6 ms | **28.1 ms** | 43.7 ms |
| Orders out of time (5 s) | **1** | 3 | 3 |
| Cartons differ from CP-SAT | – | 0 | 0 |

- **Same answers:** in all 3 runs, every solver proved the same cartons on every order it finished.
- **CP-SAT wins production:** 2.0× faster than Gurobi. It is 3.7× faster on “doesn't fit” proofs, which make up most of the solver's work in production.
- **Gurobi is the fastest at finding layouts:** 1.4× faster than CP-SAT, and the fastest solver on about 1,730 orders when every combination is solved.
- **Same time-outs for both MILP solvers:** Gurobi and CPLEX ran out of time on exactly the same orders in every run, which points to the shared big-M model, not the vendor.
  - Order 31 (6 items): both returned Box4 + Box4 + Box9, where CP-SAT proved Box8 + Box9 in about 0.3 s.
- **Ranking:** the same in every run.
  - Run 3 was about 1.6× slower for all solvers because the PC was busier; that is why medians are used.
  - No run had a time above the 5 s limit, so nothing like the earlier sleep problem.
- **Still open:** the 111 largest orders (18–32 items) need the academic licences for Gurobi and CPLEX.
