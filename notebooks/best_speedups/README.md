# Best mode speed-ups and solver comparison

Everything in this folder is self-contained. The project's own code (`src/`, `tests/`,
the top-level README) is **unchanged**; the sped-up Best lives here as its own module.

## What is here

| Path | What it is |
|---|---|
| `best_speedup_solver.py` | The sped-up Best (`BestFitSolver`, registered name `best_fit_speedups`). Same search as the project's Best, plus the overflow fix and five speed-ups, each switchable on/off. |
| `RESULTS.md` | Speed-up results: what each speed-up does and how much time it saves. |
| `benchmark_best_speedups.py` | Before/after benchmark on the dataset and on large orders → `dataset_*`, `large_*`. |
| `run_scaling.py` | Scaling runs, all speed-ups off vs on → `scaling_before/`, `scaling_after/`. |
| `plot_speedups.py` | Draws the charts in `charts/`. |
| `py3dbp/` | py3dbp library as an outside baseline (`py3dbp_solver.py`, benchmark, `results.csv`). |
| `solver_comparison/` | Best with Gurobi and CPLEX in place of CP-SAT; benchmark and results (see its README). |
| `overflow_check/` | Rerun of the seven unproven orders and the carton-size test with the overflow fix (22 Dec 2026). |
| `test_results_2026-12-06/` | Saved output of the full test run on 6 Dec 2026. |
| `tests/` | 63 tests for all of the above (`conftest.py` sets the import paths). |

## What changed compared with the project's Best

1. **Overflow fix.** The fill-cap constraint scaled volumes by 1000³, which exceeds CP-SAT's
   int64 range. Cartons above about 92 L (e.g. 600 × 400 × 400 mm) stop Best with a
   `TypeError`, and orders with more than about 46 L of items return Fast's plan with the
   status `time_limit` (see `overflow_check/`). It now uses unscaled mm³ (test: `tests/test_speedup_overflow.py`).
2. **Five speed-ups**, all on by default, each with an on/off switch: `reuse_incumbent`,
   `hint_incumbent`, `carton_symmetry`, `item_symmetry`, `pair_pruning` (explained in `RESULTS.md`).
   All off = the original Best.
3. **New result source `fast_proven_optimal`.** Fast's layout is returned because every
   better carton combination was proven impossible.

Where both versions finish, the proven cartons are the same. Within the 5 s limit, a few orders
change between proven and time limit (see `RESULTS.md`).

## How to run (from the repo root)

```powershell
pip install -r requirements.txt
pip install py3dbp matplotlib          # baseline and charts
python -m pytest notebooks/best_speedups/tests
python notebooks/best_speedups/benchmark_best_speedups.py
python notebooks/best_speedups/run_scaling.py
python notebooks/best_speedups/plot_speedups.py
python notebooks/best_speedups/py3dbp/benchmark_py3dbp_baseline.py
python notebooks/best_speedups/solver_comparison/benchmark_gurobi_vs_cpsat.py --with-cplex
```

Gurobi (`gurobipy`) and CPLEX (`cplex`, `docplex`) are optional. Their tests skip when the
package is missing. The free licences limit model size (Gurobi 2,000 variables/constraints,
about 23 items; CPLEX 1,000, about 17 items); larger orders are recorded as `size_limit`.
Tested with Python 3.13 and OR-Tools 9.15.
