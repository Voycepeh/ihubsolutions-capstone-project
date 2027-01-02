# CP-SAT vs Gurobi vs CPLEX inside Best

Orders: 2000 (5 s Best budget, 1 thread, seed 0)

Skipped 111 orders too large for a free solver licence (Gurobi restricted / CPLEX Community) (compared on the remaining 1889).

| Variant | Median ms | Mean ms | P95 ms | Max ms | Total s | Not proven | Cartons differ from CP-SAT |
|---|---:|---:|---:|---:|---:|---:|---:|
| cpsat_reuse | 2.0 | 21.83 | 111.4 | 5005.64 | 41.23 | 1 | 0 |
| gurobi_reuse | 1.94 | 44.33 | 172.88 | 5013.52 | 83.75 | 3 | 0 |
| cplex_reuse | 2.03 | 46.58 | 187.1 | 5008.64 | 87.99 | 3 | 0 |
| cpsat_solve | 29.79 | 48.46 | 165.66 | 5006.12 | 91.54 | 1 | 0 |
| gurobi_solve | 9.33 | 52.78 | 174.9 | 5020.07 | 99.71 | 3 | 0 |
| cplex_solve | 22.64 | 68.79 | 225.16 | 5015.49 | 129.94 | 3 | 0 |

## Per carton combination (E4, "Don't redo Fast's work" off)

| Variant | Answer | Combinations | Median ms | Mean ms | Total s |
|---|---|---:|---:|---:|---:|
| cpsat_solve | infeasible | 635 | 5.35 | 11.88 | 7.54 |
| cpsat_solve | feasible | 1888 | 25.18 | 39.61 | 74.78 |
| cpsat_solve | unknown | 1 | 5,002.04 | 5,002.04 | 5.00 |
| gurobi_solve | infeasible | 631 | 4.23 | 44.22 | 27.90 |
| gurobi_solve | feasible | 1886 | 5.79 | 28.07 | 52.94 |
| gurobi_solve | unknown | 3 | 4,998.25 | 4,431.96 | 13.30 |
| cplex_solve | infeasible | 633 | 11.10 | 47.28 | 29.93 |
| cplex_solve | feasible | 1886 | 17.01 | 43.67 | 82.36 |
| cplex_solve | unknown | 3 | 4,999.47 | 4,110.06 | 12.33 |
