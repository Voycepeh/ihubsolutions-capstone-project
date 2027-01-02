# Final code testing (6 December 2026)

Run on the 6Dec repository after restoring the 88 `notebooks/best_speedups/` files missing from the upload.
Windows 11, Python 3.13.15, OR-Tools 9.15, Gurobi 13.0.3 (restricted licence), CPLEX 22.2 Community.

| Check | Result |
|---|---|
| Full test suite: `python -m pytest` (`full_suite.txt`, `full_suite.xml`) | **147 passed**, 0 skipped, 0 failed (25 s) |
| Project tests only (`tests/`), before the restore | 84 passed |
| Solver guardrail simulation (`notebooks/Simulated Rule Proof.ipynb`, code cells run as a script) | **6/6 scenarios pass in both Fast and Best** |
| Speed-up benchmark, 5-order smoke run (run from a scratch copy so saved results stay untouched) | Runs; same cartons at every stage |
| Three-way solver benchmark `--with-cplex --limit 5` | Runs; CP-SAT, Gurobi and CPLEX agree |
| py3dbp baseline `--limit 5` | Runs; 5/5 valid |
| `run_scaling.py`, `plot_speedups.py`, deck builders | Import and run |

Tests per file: `tests/` 84 (rules 39, engine 12, built-in strategies 12, validate 9, registry 3, benchmark comparison 3, trace 2, visualize 2, display 1, benchmark leakage 1);
`notebooks/best_speedups/tests/` 63 (speed-ups 37, Gurobi 11, CPLEX 11, py3dbp 3, overflow 1).

Not rerun: the full 2,000-order benchmarks (results unchanged since the code is unchanged). The 111 largest orders still cannot run with Gurobi/CPLEX until the academic licences are activated.
