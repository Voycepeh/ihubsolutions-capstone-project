# CP-SAT vs Gurobi vs CPLEX inside Best

Orders: 2000 (5 s Best budget, 1 thread, seed 0)

Skipped 111 orders too large for a free solver licence (Gurobi restricted / CPLEX Community) (compared on the remaining 1889).

| Variant | Median ms | Mean ms | P95 ms | Max ms | Total s | Not proven | Cartons differ from CP-SAT |
|---|---:|---:|---:|---:|---:|---:|---:|
| cpsat_reuse | 3.35 | 34.38 | 164.92 | 5008.57 | 64.95 | 1 | 0 |
| gurobi_reuse | 3.27 | 69.18 | 294.64 | 5019.9 | 130.67 | 4 | 0 |
| cplex_reuse | 3.32 | 71.26 | 321.21 | 5027.8 | 134.61 | 4 | 0 |
| cpsat_solve | 49.87 | 76.52 | 262.11 | 5008.43 | 144.55 | 1 | 0 |
| gurobi_solve | 15.53 | 82.32 | 296.04 | 5015.25 | 155.51 | 4 | 0 |
| cplex_solve | 37.47 | 105.06 | 325.07 | 5025.19 | 198.46 | 4 | 0 |

## Per carton combination (E4, "Don't redo Fast's work" off)

| Variant | Answer | Combinations | Median ms | Mean ms | Total s |
|---|---|---:|---:|---:|---:|
| cpsat_solve | infeasible | 635 | 9.05 | 19.34 | 12.28 |
| cpsat_solve | feasible | 1888 | 42.07 | 63.85 | 120.55 |
| cpsat_solve | unknown | 1 | 5,001.13 | 5,001.13 | 5.00 |
| gurobi_solve | infeasible | 630 | 6.95 | 66.42 | 41.85 |
| gurobi_solve | feasible | 1885 | 9.76 | 46.59 | 87.83 |
| gurobi_solve | unknown | 4 | 4,998.04 | 4,219.08 | 16.88 |
| cplex_solve | infeasible | 632 | 18.18 | 68.82 | 43.49 |
| cplex_solve | feasible | 1885 | 27.58 | 69.70 | 131.38 |
| cplex_solve | unknown | 4 | 5,005.85 | 3,806.77 | 15.23 |
