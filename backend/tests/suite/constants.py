"""Constants shared by the pytest suite.

Deliberately side-effect free, and deliberately *not* in conftest.py. Importing
conftest from a test module makes Python load it a second time under a different
name (``tests.suite.conftest`` alongside pytest's own ``conftest``), which
re-runs its module-level engine swap and leaves the app pointing at a second,
schema-less database while the fixtures populate the first. The failure surfaces
as "no such table: users", nowhere near the cause.
"""

TEST_PASSWORD = "correct-horse-battery"
