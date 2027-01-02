# Test run: 11 November 2026

Environment: Windows 11, Python 3.13.15, Gurobi 13.0.3 (restricted licence), OR-Tools 9.15.6755, pytest 9.2.0. Run on the team PC after Smart App Control was turned off; before that, Windows blocked Gurobi from loading.

| Run | Result | Files |
|---|---|---|
| Gurobi backend tests (`notebooks/best_speedups/tests/test_gurobi_backend.py`) | **11 passed** in 6.5 s | `gurobi_tests.txt`, `gurobi_tests.xml` |
| Full project suite (`python -m pytest`) | **136 passed**, 0 skipped, in 30 s | `full_suite.txt`, `full_suite.xml` |

What the Gurobi tests check:

- On all five Best speed-up test cases, with speed-ups off and with all on, Gurobi proves the same cartons as CP-SAT, and its plan passes the engine's validator (10 tests).
- On the "greedy trap" case, Gurobi finds the single Box8 that Fast misses. Every position it returns is an exact multiple of 0.001 mm (1 test).

`.txt` files are the console output; `.xml` files are JUnit reports that CI tools and test viewers can read.

To reproduce, from the repo folder:

```bash
python -m pytest -v notebooks/best_speedups/tests/test_gurobi_backend.py
python -m pytest -q
```

## Benchmark rerun: CP-SAT vs Gurobi on 2,000 iHub orders

```bash
python notebooks/best_speedups/solver_comparison/benchmark_gurobi_vs_cpsat.py --prefix benchmark --out-dir notebooks/best_speedups/solver_comparison/test_run_2026-11-11
```

Files: `benchmark_summary.md`, `benchmark_summary.csv`, `benchmark_per_order.csv`, `benchmark_per_choice.csv`, `benchmark_console.txt`.

- Setup: 5 s Best budget, 1 thread, seed 0.
- Licence: Gurobi's restricted licence. 8 orders with 23–32 items were too large for it, so the comparison covers 1,992 orders.

| Variant | Median ms | Mean ms | P95 ms | Total s | Not proven (time limit) |
|---|---:|---:|---:|---:|---:|
| CP-SAT, production (E1) | 3.0 | 35.5 | 164 | 71 | 1 |
| Gurobi, production (E1) | 3.0 | 68.2 | 252 | 136 | 4 |
| CP-SAT, solves every choice (E2) | 40.9 | 105.7 | 474 | 210 | 1 |
| Gurobi, solves every choice (E2) | 13.0 | 103.0 | 611 | 205 | 4 |

| Answer (E2, build + solve) | CP-SAT mean ms / total s | Gurobi mean ms / total s |
|---|---|---|
| Doesn't fit (~633 proofs) | 15.9 / 10.1 | 59.0 / 37.2 |
| Fits (~1,990 layouts) | 93.0 / 185.1 | 69.8 / 138.8 |

**Compared with the first run (9 November, `../restricted_licence_*`):**

- Every timing is about 2× higher for **both** solvers, which suggests the PC was busier during this run. The two solvers run back to back on each order, so the comparison between them is still fair.
- **Same conclusions:**
  - Both solvers prove the same cartons on every order where both finish.
  - Gurobi is faster on typical orders: it was faster on 1,814 of 1,992 orders with every choice solved, with a median of 13 ms vs 41 ms.
  - CP-SAT is better in the production setting: mean 35 ms vs 68 ms, P95 164 ms vs 252 ms.
  - CP-SAT is far faster at "doesn't fit" proofs: mean 16 ms vs 59 ms, and 10 s vs 37 s in total.
- **Time limits:** Gurobi hit the limit on 4 orders (31, 459, 1455, 1652), one more than in the first run (order 459). CP-SAT hit it on 1 order (1455).
- **Worse cartons:** order 31 is still the only order where hitting the time limit gave Gurobi worse cartons. It used Box4 + Box4 + Box9 where CP-SAT proved Box8 + Box9.
