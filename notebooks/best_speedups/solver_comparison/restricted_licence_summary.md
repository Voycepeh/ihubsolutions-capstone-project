# CP-SAT vs Gurobi inside Best

Orders: 2000 (5 s Best budget, 1 thread, seed 0)

Skipped 8 orders where Gurobi's restricted licence was too small (compared on the remaining 1992).

| Variant | Median ms | Mean ms | P95 ms | Max ms | Total s | Not proven | Cartons differ from CP-SAT |
|---|---:|---:|---:|---:|---:|---:|---:|
| cpsat_reuse | 1.64 | 18.01 | 77.95 | 5004.91 | 35.88 | 1 | 0 |
| gurobi_reuse | 1.62 | 35.27 | 127.9 | 5006.22 | 70.25 | 3 | 0 |
| cpsat_solve | 22.97 | 53.27 | 164.3 | 5003.78 | 106.11 | 1 | 0 |
| gurobi_solve | 7.02 | 52.99 | 242.67 | 5011.4 | 105.56 | 3 | 0 |

## Per carton combination (E4, "Don't redo Fast's work" off)

| Variant | Answer | Combinations | Median ms | Mean ms | Total s |
|---|---|---:|---:|---:|---:|
| cpsat_solve | infeasible | 635 | 3.87 | 8.36 | 5.31 |
| cpsat_solve | feasible | 1991 | 19.42 | 45.54 | 90.67 |
| cpsat_solve | unknown | 1 | 5,000.68 | 5,000.68 | 5.00 |
| gurobi_solve | infeasible | 633 | 3.10 | 36.86 | 23.33 |
| gurobi_solve | feasible | 1989 | 4.36 | 32.68 | 65.00 |
| gurobi_solve | unknown | 3 | 4,992.27 | 3,612.91 | 10.84 |
