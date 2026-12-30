#!/usr/bin/env python
"""Runs both backend test suites.

    ./venv/bin/python tests/run_all.py

* ``tests/suite/`` is the pytest suite.
* ``tests/test_*.py`` are standalone programs, one per feature. Each swaps the
  database engine for its own temporary one at import time, so each needs a fresh
  process. This runner starts them one by one.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
BACKEND_DIR = TESTS_DIR.parent
PYTHON = sys.executable


def _run(label: str, argv: list[str]) -> bool:
    print(f"\n{'=' * 70}\n  {label}\n{'=' * 70}", flush=True)
    completed = subprocess.run(argv, cwd=BACKEND_DIR)
    return completed.returncode == 0


def main() -> int:
    results: dict[str, bool] = {}

    results["pytest suite"] = _run(
        "pytest suite (tests/suite)", [PYTHON, "-m", "pytest", "tests/suite", "-q"]
    )

    for script in sorted(TESTS_DIR.glob("test_*.py")):
        results[script.name] = _run(script.name, [PYTHON, str(script)])

    print(f"\n{'=' * 70}\n  SUMMARY\n{'=' * 70}")
    for label, ok in results.items():
        print(f"  {'PASS' if ok else 'FAIL'}  {label}")

    failed = [label for label, ok in results.items() if not ok]
    print(f"\n  {len(results) - len(failed)}/{len(results)} suites passed")
    if failed:
        print(f"  Failed: {', '.join(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
