# Add bounded queue worker execution and cooperative shutdown reports

- `validate_worker_limits`
- `stop_requested`
- `run_bounded`
- `run_until_idle`
- `combine_stop`
- `deadline_stop`
- `worker_report`
- `run_timed`
- `require_idle`
- `drain_checked`

Test: `python -m pytest -q tests/test_bounded_worker_shutdown_20261219.py`. CI pending.

Cooperative shutdown checks between jobs; it cannot interrupt a blocking handler. Idle is a single observed empty poll.
