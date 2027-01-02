# Three-way run: CP-SAT vs Gurobi vs CPLEX (11 November 2026)

```bash
python notebooks/best_speedups/solver_comparison/benchmark_gurobi_vs_cpsat.py --with-cplex --prefix three_way --out-dir notebooks/best_speedups/solver_comparison/cplex_run_2026-11-11
```

**Setup**

- Windows 11, Python 3.13.15.
- Solvers:
  - OR-Tools CP-SAT 9.15.
  - Gurobi 13.0.3, restricted licence.
  - CPLEX 22.2 Community Edition via docplex.
- All three run with a 5 s Best budget, 1 thread and seed 0, back to back on every order.

**Models**

- Gurobi and CPLEX solve the **identical MILP**: `gurobi_backend.py` and `cplex_backend.py`, built constraint for constraint.
- CP-SAT runs production Best's own constraint model.

| File | Contents |
|---|---|
| `three_way_summary.md` / `.csv` | Summary tables |
| `three_way_per_order.csv` | Every order, every variant: cartons, runtime, proven, source |
| `three_way_per_choice.csv` | Every carton combination a solver answered: status, time, model size |
| `three_way_console.txt` | Console log of the main run |
| `rerun_order.py` | Rerun of order 1264 (see "Data correction") |

## Coverage

CPLEX Community is limited to 1,000 variables and 1,000 constraints, and Gurobi's restricted licence to 2,000 / 2,000.

- 111 orders were too large for CPLEX Community; 8 of those were also too large for Gurobi.
- The three-way comparison therefore uses the **1,889 orders that every solver could run (1–17 items, 94% of the dataset)**.

## Results (1,889 orders)

**Production setting**, with "Don't redo Fast's work" on (E1):

| Solver | Median ms | Mean ms | P95 ms | Total s | Not proven (time limit) |
|---|---:|---:|---:|---:|---:|
| **CP-SAT** | 2.4 | **23.8** | **123** | **45** | **1** |
| Gurobi | 2.3 | 48.6 | 171 | 92 | 3 |
| CPLEX | 2.5 | 53.3 | 183 | 101 | 4 |

**Solver answers every carton combination**, with "Don't redo Fast's work" off (E2):

| Solver | Median ms | Mean ms | P95 ms | Total s | Fastest on (orders) |
|---|---:|---:|---:|---:|---:|
| CP-SAT | 33.9 | **57.4** | **174** | **108** | 102 |
| Gurobi | **11.0** | 59.0 | 178 | 111 | **1,735** |
| CPLEX | 28.3 | 79.5 | 237 | 150 | 52 |

**Time per answer type** (E2, build + solve per carton combination):

| Answer | CP-SAT mean / total | Gurobi mean / total | CPLEX mean / total |
|---|---|---|---|
| Doesn't fit (~630 proofs) | **17 ms / 11 s** | 58 ms / 37 s | 57 ms / 36 s |
| Fits (~1,885 layouts) | 46 ms / 88 s | **27 ms / 51 s** | 48 ms / 91 s |

## Findings

1. **Same answers.** All three solvers proved the same cartons on every order where they finished.
2. **"Doesn't fit" proofs are a MILP weakness, not a Gurobi one.**
   - Gurobi and CPLEX are almost identical on proofs (58 vs 57 ms mean) and both about **3.4× slower than CP-SAT**.
   - The two MILP solvers share the model, so the gap comes from the **big-M formulation**, not the vendor.
3. **Gurobi is the fastest at finding layouts** (mean 27 ms vs 46 for CP-SAT and 48 for CPLEX), so it wins most individual orders when every combination is solved (1,735 of 1,889).
4. **CP-SAT wins the production setting.**
   - With "Don't redo Fast's work" on, most remaining solver work is proving "doesn't fit".
   - CP-SAT's mean is half of Gurobi's and CPLEX's, its P95 is the lowest, and it has the fewest timeouts.
5. **Time limits.**
   - **CP-SAT** timed out on 1 order (1455), which every solver failed on.
   - **Gurobi and CPLEX** both also timed out on orders 31, 459 and 1652, with the same pattern.
   - On **order 31** (6 items), both MILP solvers returned **worse cartons** (Box4 + Box4 + Box9), where CP-SAT proved Box8 + Box9 in a fraction of a second.
6. **CPLEX vs Gurobi.**
   - Gurobi is faster on the same model, mostly when finding layouts.
   - Part of CPLEX's gap is Python model building: model building is about 34% of CPLEX's time per combination (via docplex), vs about 19% for Gurobi (via gurobipy).
7. **Cost.**
   - CP-SAT is free for iHub to deploy.
   - Gurobi and CPLEX are free for academic use only; production use needs a commercial licence.

**Conclusion for the report:** keep CP-SAT. A MILP solver (Gurobi) finds layouts faster, but Best's production workload is dominated by "doesn't fit" proofs. On those proofs both MILP solvers are about 3× slower and less reliable, and CP-SAT costs nothing to deploy.

## Data correction

The PC went to sleep for **4 h 43 min** (Windows Power-Troubleshooter log: 08:53–13:36 UTC) while CPLEX was solving **order 1264** in the production variant. That recorded a 16,997 s runtime, which pushed CPLEX's production mean from about 53 ms to 9,050 ms. `rerun_order.py 1264` re-measured that order with all six variants back to back and rebuilt the summary; every other order is from the main run. Before long runs, set the PC not to sleep (Settings → System → Power).

## Limitations

- The 111 largest orders (18–32 items) are excluded by the free licences. These are the orders where proof difficulty grows fastest, so the gap would likely widen. The academic licences (Gurobi named-user, IBM Academic Initiative CPLEX) would remove the limit.
- Absolute times vary with machine load: the two Gurobi runs on 9 and 11 November differed by about 2×. Comparisons within one run are fair because the solvers run back to back on every order.
