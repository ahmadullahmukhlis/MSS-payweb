# Add scheduler callback failure isolation and structured execution reports

- `validate_callbacks`
- `run_isolated`
- `successful_names`
- `failed_names`
- `failure_types`
- `execution_report`
- `require_successful`
- `select_callbacks`
- `retry_failed`
- `run_selected`

Test: `python -m pytest -q tests/test_scheduler_isolated_execution_20261219.py`. CI pending.

Synchronous callbacks; no timeout or process isolation. Retry requires idempotent callbacks and explicit confirmation.
