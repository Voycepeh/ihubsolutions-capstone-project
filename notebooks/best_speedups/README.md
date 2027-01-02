# Overflow check, 22 December 2026

Shows how the int64 overflow in Best's fill constraint appears, and what changes with the fix.
Run it from the repository root (about one minute):

    python notebooks/best_speedups/overflow_check/check_overflow.py

## Result

* **Large orders.** Orders 94, 821, 900, 1116, 1229 and 1245 hold more than about 46 L of items. In the
  delivered package CP-SAT returns `MODEL_INVALID` for each, and Best reports `time_limit` with Fast's plan.
* **With the overflow fix only** (all five speed-ups off), all six were proven in all three runs, the slowest in
  2.2 s. Order 821 improves from Box4 + Box9 + Box9 to Box2 + Box9 + Box9. The other five keep Fast's cartons.
* **Order 1455** is a real time-out (`UNKNOWN` after five seconds) with and without the fix.
* **Large cartons.** Above about 92 L usable volume at 100% fill, or 132 L at 70%, the delivered Best raises a
  `TypeError`. The fixed version solves the same cartons.

## Limits

* Eight orders and five test cartons were run, not all 2,000 orders.
* Proof within five seconds depends on machine load. In a first single run, made while other tasks were using the PC,
  orders 821, 1229 and 1245 passed five seconds with the fix and returned Fast's plan. `MODEL_INVALID` appeared in every run.

Files: `orders.csv`, `cartons.csv`, `versions.txt`.