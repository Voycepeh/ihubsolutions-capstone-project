# CP-SAT vs Gurobi inside Best

Orders: 2000 (5 s Best budget, 1 thread, seed 0)

Skipped 8 orders where Gurobi's restricted licence was too small (compared on the remaining 1992).

| Variant | Median ms | Mean ms | P95 ms | Max ms | Total s | Not proven | Cartons differ from CP-SAT |
|---|---:|---:|---:|---:|---:|---:|---:|
| cpsat_reuse | 3.03 | 35.49 | 164.06 | 5011.4 | 70.69 | 1 | 0 |
| gurobi_reuse | 2.99 | 68.17 | 251.7 | 5014.58 | 135.79 | 4 | 0 |
| cpsat_solve | 40.87 | 105.67 | 473.94 | 5009.63 | 210.49 | 1 | 0 |
| gurobi_solve | 13.03 | 103.03 | 611.21 | 5027.88 | 205.24 | 4 | 0 |

## Per carton combination (E4, "Don't redo Fast's work" off)

| Variant | Answer | Combinations | Median ms | Mean ms | Total s |
|---|---|---:|---:|---:|---:|
| cpsat_solve | infeasible | 635 | 7.64 | 15.92 | 10.11 |
| cpsat_solve | feasible | 1991 | 35.05 | 92.99 | 185.14 |
| cpsat_solve | unknown | 1 | 5,002.50 | 5,002.50 | 5.00 |
| gurobi_solve | infeasible | 630 | 5.18 | 59.00 | 37.17 |
| gurobi_solve | feasible | 1988 | 8.12 | 69.83 | 138.83 |
| gurobi_solve | unknown | 4 | 5,001.35 | 4,162.34 | 16.65 |
