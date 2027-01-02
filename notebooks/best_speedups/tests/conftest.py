"""Test setup for notebooks/best_speedups.

Puts this folder's modules on the import path (the sped-up Best, the py3dbp
baseline and the Gurobi/CPLEX backends) and gives every test a clean solver
registry, like the repo's own tests/conftest.py. The repo's pytest.ini adds
src/ so ``bin_packing_3d`` imports work.

    python -m pytest notebooks/best_speedups/tests
"""
import sys
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
FOLDER = TESTS.parent  # notebooks/best_speedups
for path in (TESTS, FOLDER / "solver_comparison", FOLDER / "py3dbp", FOLDER):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from bin_packing_3d.solvers import list_registered_solvers, unregister_solver  # noqa: E402


@pytest.fixture(autouse=True)
def clean_solver_registry():
    for name in list_registered_solvers():
        unregister_solver(name)
    yield
    for name in list_registered_solvers():
        unregister_solver(name)
