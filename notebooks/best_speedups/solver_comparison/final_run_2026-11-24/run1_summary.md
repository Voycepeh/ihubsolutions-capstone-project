# CP-SAT vs Gurobi vs CPLEX inside Best

Orders: 2000 (5 s Best budget, 1 thread, seed 0)

Skipped 111 orders too large for a free solver licence (Gurobi restricted / CPLEX Community) (compared on the remaining 1889).

| Variant | Median ms | Mean ms | P95 ms | Max ms | Total s | Not proven | Cartons differ from CP-SAT |
|---|---:|---:|---:|---:|---:|---:|---:|
| cpsat_reuse | 1.98 | 21.19 | 96.38 | 5004.72 | 40.03 | 1 | 0 |
| gurobi_reuse | 1.94 | 43.23 | 167.75 | 5015.02 | 81.66 | 3 | 0 |
| cplex_reuse | 2.01 | 45.27 | 184.75 | 5011.89 | 85.51 | 3 | 0 |
| cpsat_solve | 28.95 | 45.86 | 149.41 | 5004.82 | 86.63 | 1 | 0 |
| gurobi_solve | 9.11 | 50.95 | 171.38 | 5005.86 | 96.25 | 3 | 0 |
| cplex_solve | 22.16 | 65.61 | 188.79 | 5015.24 | 123.94 | 3 | 0 |

## Per carton combination (E4, "Don't redo Fast's work" off)

| Variant | Answer | Combinations | Median ms | Mean ms | Total s |
|---|---|---:|---:|---:|---:|
| cpsat_solve | infeasible | 635 | 5.31 | 11.33 | 7.20 |
| cpsat_solve | feasible | 1888 | 24.34 | 37.27 | 70.36 |
| cpsat_solve | unknown | 1 | 5,000.91 | 5,000.91 | 5.00 |
| gurobi_solve | infeasible | 631 | 4.07 | 42.89 | 27.07 |
| gurobi_solve | feasible | 1886 | 5.63 | 26.85 | 50.63 |
| gurobi_solve | unknown | 3 | 4,989.70 | 4,412.70 | 13.24 |
| cplex_solve | infeasible | 633 | 10.81 | 46.56 | 29.47 |
| cplex_solve | feasible | 1886 | 16.68 | 41.00 | 77.33 |
| cplex_solve | unknown | 3 | 5,006.38 | 4,027.92 | 12.08 |
