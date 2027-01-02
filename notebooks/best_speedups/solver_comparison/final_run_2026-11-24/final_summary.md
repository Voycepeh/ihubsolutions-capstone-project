# Final run: CP-SAT vs Gurobi vs CPLEX (24 November 2026)

3 full runs, back to back. Orders compared per run: 1889.
Each number is the median of the runs; the range across runs is shown in brackets when they differ.

| Variant | Median ms | Mean ms | P95 ms | Total s | Not proven | Cartons differ from CP-SAT |
|---|---:|---:|---:|---:|---:|---:|
| cpsat_reuse | 2.0 (2.0–3.4) | 21.8 (21.2–34.4) | 111.4 (96.4–164.9) | 41.2 (40.0–65.0) | 1 | 0 |
| gurobi_reuse | 1.9 (1.9–3.3) | 44.3 (43.2–69.2) | 172.9 (167.8–294.6) | 83.8 (81.7–130.7) | 3 (3–4) | 0 |
| cplex_reuse | 2.0 (2.0–3.3) | 46.6 (45.3–71.3) | 187.1 (184.8–321.2) | 88.0 (85.5–134.6) | 3 (3–4) | 0 |
| cpsat_solve | 29.8 (28.9–49.9) | 48.5 (45.9–76.5) | 165.7 (149.4–262.1) | 91.5 (86.6–144.6) | 1 | 0 |
| gurobi_solve | 9.3 (9.1–15.5) | 52.8 (51.0–82.3) | 174.9 (171.4–296.0) | 99.7 (96.2–155.5) | 3 (3–4) | 0 |
| cplex_solve | 22.6 (22.2–37.5) | 68.8 (65.6–105.1) | 225.2 (188.8–325.1) | 129.9 (123.9–198.5) | 3 (3–4) | 0 |

## Per carton combination (solve setting, build + solve)

| Solver | Doesn't fit: mean ms | Fits: mean ms |
|---|---:|---:|
| cpsat | 11.9 (11.3–19.3) (~635 answers) | 39.6 (37.3–63.9) (~1,888 answers) |
| gurobi | 44.2 (42.9–66.4) (~631 answers) | 28.1 (26.8–46.6) (~1,886 answers) |
| cplex | 47.3 (46.6–68.8) (~633 answers) | 43.7 (41.0–69.7) (~1,886 answers) |

## Fastest solver per order (solve setting)

| Solver | Orders |
|---|---:|
| cpsat | 100 (96–102) |
| gurobi | 1,730 (1,728–1,736) |
| cplex | 59 (57–59) |

## Orders not proven within the time limit, per run

| Variant | run1 | run2 | run3 |
|---|---|---|---|
| cpsat_reuse | 1455 | 1455 | 1455 |
| gurobi_reuse | 31, 1455, 1652 | 31, 1455, 1652 | 31, 459, 1455, 1652 |
| cplex_reuse | 31, 1455, 1652 | 31, 1455, 1652 | 31, 459, 1455, 1652 |
| cpsat_solve | 1455 | 1455 | 1455 |
| gurobi_solve | 31, 1455, 1652 | 31, 1455, 1652 | 31, 459, 1455, 1652 |
| cplex_solve | 31, 1455, 1652 | 31, 1455, 1652 | 31, 459, 1455, 1652 |

## Order 31 (6 items): cartons chosen, per run

| Variant | run1 | run2 | run3 |
|---|---|---|---|
| cpsat_reuse | Box8,Box9 (277 ms) | Box8,Box9 (292 ms) | Box8,Box9 (361 ms) |
| gurobi_reuse | Box4,Box4,Box9 (5,004 ms) | Box4,Box4,Box9 (4,999 ms) | Box4,Box4,Box9 (5,004 ms) |
| cplex_reuse | Box4,Box4,Box9 (5,003 ms) | Box4,Box4,Box9 (5,001 ms) | Box4,Box4,Box9 (5,009 ms) |
| cpsat_solve | Box8,Box9 (200 ms) | Box8,Box9 (199 ms) | Box8,Box9 (352 ms) |
| gurobi_solve | Box4,Box4,Box9 (4,992 ms) | Box4,Box4,Box9 (4,998 ms) | Box4,Box4,Box9 (5,006 ms) |
| cplex_solve | Box4,Box4,Box9 (5,010 ms) | Box4,Box4,Box9 (5,001 ms) | Box4,Box4,Box9 (5,000 ms) |
