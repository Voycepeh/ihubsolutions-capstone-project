# Solver comparison: CP-SAT vs Gurobi vs CPLEX

> **Latest results:**
> - [`cplex_run_2026-11-11/README.md`](cplex_run_2026-11-11/README.md): three-way comparison on 1,889 orders.
> - [`test_run_2026-11-11/README.md`](test_run_2026-11-11/README.md): tests plus the CP-SAT vs Gurobi rerun.
>
> CPLEX uses `cplex_backend.py`, the same MILP as Gurobi. Run it with `--with-cplex`; it needs `pip install cplex docplex`.

Benchmark-only code. Production Best (`src/bin_packing_3d/strategies/best.py`) is unchanged.

## What is compared

Best has two layers:

1. **Best's carton search:** it tries carton combinations from best to worst and stops at the first that fits. This layer is **the same for every solver**.
2. **The "does it fit?" solver:** this is the only layer swapped.

| Variant | Solver | Non-overlap written as |
|---|---|---|
| `cpsat_*` | OR-Tools CP-SAT (production) | Native either/or constraints (`OnlyEnforceIf`) |
| `gurobi_*` | Gurobi MILP (`gurobi_backend.py`) | Big-M constraints |

Both variants share the same Fast incumbent, carton order, fill cap, buffer, rotation rules, time budget (5 s), thread count (1) and seed (0).

## Files

| File | Purpose |
|---|---|
| `gurobi_backend.py` | `GurobiBestSolver`: Best with a MILP model in place of the CP-SAT model |
| `benchmark_gurobi_vs_cpsat.py` | Runs all variants back to back on each order and writes CSV and Markdown results |
| `notebooks/best_speedups/tests/test_gurobi_backend.py` | Gurobi proves the same cartons as CP-SAT on the speed-up test cases, and its layouts are valid |

## The Gurobi MILP model (per carton combination)

- **Variables:** a binary for each orientation, a binary for each carton assignment, continuous x/y/z positions, and one binary for each pair of items and each separation direction (shared across cartons).
- **Constraints:**
  - each item takes exactly one orientation and exactly one carton;
  - each item stays inside its carton (big-M on the assignment);
  - weight and the 70% fill cap per carton;
  - two items in the same carton must be separated along at least one axis (big-M on direction).
- **Speed-up options:** the same on/off flags as CP-SAT Best.
  - Pair pruning and carton symmetry are identical.
  - Item symmetry is a linear version: identical items take non-decreasing carton order, and z order within a carton.
  - The hint becomes a MIP start.
- **Exact positions:** after solving, positions are rebuilt from the chosen separation directions with a longest-path pass on each axis. Every placement is then an exact multiple of 0.001 mm and passes the engine's validator, whatever the MILP tolerances.
- **No objective:** Gurobi stops at the first layout (`SolutionLimit=1`), as CP-SAT does.

## Setup

```bash
pip install gurobipy ortools
```

`pip` installs a **restricted licence**: models of up to 2,000 variables and 2,000 constraints. That covers small and medium orders. Larger orders are logged as `size_limit` and left out of the comparison.

For the full dataset, get the free **academic named-user licence** from gurobi.com and activate it yourself while on the NUS network or VPN:

```bash
grbgetkey <your-licence-key>
```

## Run

```bash
python -m pytest -q notebooks/best_speedups/tests/test_gurobi_backend.py
python notebooks/best_speedups/solver_comparison/benchmark_gurobi_vs_cpsat.py --limit 100 --prefix smoke
python notebooks/best_speedups/solver_comparison/benchmark_gurobi_vs_cpsat.py --prefix restricted_licence
```

Outputs (next to the script): `<prefix>_per_order.csv`, `<prefix>_per_choice.csv`, `<prefix>_summary.csv` and `<prefix>_summary.md`.

- `*_reuse` variants: production setting (E1). Most orders end at Fast's own carton choice without calling the solver.
- `*_solve` variants: "Don't redo Fast's work" turned off (E2), so the solver answers every combination.
- The per-choice table (E4) splits time into "doesn't fit" proofs and "fits" answers. Times include model building for both solvers.

## Results: 2,000 iHub orders, restricted Gurobi licence (9 November 2026)

Setup: Gurobi 13.0.3, OR-Tools 9.15, 5 s budget, 1 thread, seed 0. Eight orders with 23 or more items were too large for the restricted licence, so these figures cover the **1,992 orders with up to 23 items**. Raw data is in `restricted_licence_*.csv`.

| Variant | Median ms | Mean ms | P95 ms | Total s | Not proven (time limit) |
|---|---:|---:|---:|---:|---:|
| CP-SAT, production (E1) | 1.6 | 18.0 | 78 | 36 | 1 |
| Gurobi, production (E1) | 1.6 | 35.3 | 128 | 70 | 3 |
| CP-SAT, solves every choice (E2) | 23.0 | 53.3 | 164 | 106 | 1 |
| Gurobi, solves every choice (E2) | 7.0 | 53.0 | 243 | 106 | 3 |

Per carton combination (E2, model build + solve):

| Answer | Combinations | CP-SAT median / mean ms | Gurobi median / mean ms | CP-SAT total s | Gurobi total s |
|---|---:|---|---|---:|---:|
| Doesn't fit (proof) | ~634 | 3.9 / 8.4 | 3.1 / 36.9 | 5.3 | 23.3 |
| Fits (layout found) | ~1,990 | 19.4 / 45.5 | 4.4 / 32.7 | 90.7 | 65.0 |

**Findings**

1. **Same answers.** On every order both solvers proved, they proved the same cartons.
2. **Gurobi is faster on typical orders.** It was faster on 1,823 of 1,992 orders when solving every choice (median 7.0 ms vs 23.0 ms), mainly because it finds a fitting layout quickly.
3. **CP-SAT is more reliable on the hard cases.**
   - Gurobi's "doesn't fit" proofs have a long tail: their mean is 4.4× CP-SAT's, and they took 23 s in total vs 5 s.
   - Gurobi's P95 is higher (243 ms vs 164 ms), and it hit the time limit on 3 orders vs 1.
   - Order 31 has only 6 items. Gurobi spent 4 s proving two combinations can't fit, ran out of time, and returned Box4 + Box4 + Box9. CP-SAT proved Box8 + Box9 in 0.15 s.
   - This is the expected weakness of big-M non-overlap.
4. **In production (E1) CP-SAT wins:** mean 18 ms vs 35 ms, P95 78 ms vs 128 ms, and 1 timeout vs 3, with the same medians. With "Don't redo Fast's work" on, the solver is mostly called for the harder "doesn't fit" proofs, which is CP-SAT's strength.
5. **Licence:** CP-SAT is free for iHub to deploy; Gurobi needs a commercial licence in production.

**Still to do:** activate the academic licence and rerun, so the 8 largest orders (23–32 items) are included. That is where the gap is expected to grow.
