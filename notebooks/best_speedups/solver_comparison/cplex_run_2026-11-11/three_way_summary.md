# CP-SAT vs Gurobi vs CPLEX inside Best

Orders: 2000 (5 s Best budget, 1 thread, seed 0)

Skipped 111 orders too large for a free solver licence (Gurobi restricted / CPLEX Community) (compared on the remaining 1889).

| Variant | Median ms | Mean ms | P95 ms | Max ms | Total s | Not proven | Cartons differ from CP-SAT |
|---|---:|---:|---:|---:|---:|---:|---:|
| cpsat_reuse | 2.41 | 23.79 | 122.65 | 5027.19 | 44.94 | 1 | 0 |
| gurobi_reuse | 2.29 | 48.62 | 171.1 | 5010.08 | 91.84 | 3 | 0 |
| cplex_reuse | 2.47 | 53.28 | 182.5 | 5011.23 | 100.65 | 4 | 0 |
| cpsat_solve | 33.93 | 57.42 | 174.07 | 4966.6 | 108.47 | 1 | 0 |
| gurobi_solve | 11.0 | 58.99 | 178.17 | 5014.49 | 111.43 | 4 | 0 |
| cplex_solve | 28.25 | 79.51 | 236.71 | 5017.75 | 150.2 | 4 | 0 |

## Per carton combination (E4, "Don't redo Fast's work" off)

| Variant | Answer | Combinations | Median ms | Mean ms | Total s |
|---|---|---:|---:|---:|---:|
| cpsat_solve | infeasible | 635 | 8.44 | 17.26 | 10.96 |
| cpsat_solve | feasible | 1888 | 30.30 | 46.36 | 87.53 |
| cpsat_solve | unknown | 1 | 4,964.56 | 4,964.56 | 4.96 |
| gurobi_solve | infeasible | 630 | 5.92 | 58.28 | 36.71 |
| gurobi_solve | feasible | 1885 | 6.53 | 27.26 | 51.38 |
| gurobi_solve | unknown | 4 | 5,000.67 | 4,143.21 | 16.57 |
| cplex_solve | infeasible | 630 | 15.41 | 56.88 | 35.83 |
| cplex_solve | feasible | 1885 | 21.42 | 48.23 | 90.91 |
| cplex_solve | unknown | 4 | 5,005.34 | 4,303.44 | 17.21 |

Order(s) 1264 rerun on their own after the PC slept during the original measurement (see README).
