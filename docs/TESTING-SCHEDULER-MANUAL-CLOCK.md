# Deterministic scheduler clock test fixture

Use for deterministic tests of scheduler tick(now=...) and other services accepting a clock. It does not replace the system clock or simulate concurrency, worker leases or real wall-clock passage.

Run `pytest tests/test_testing_scheduler_manual_clock.py`.
