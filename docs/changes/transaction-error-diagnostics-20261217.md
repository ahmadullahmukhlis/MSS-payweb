# Add transaction SQLSTATE diagnostics and conservative retry decisions

Ten operations:
- `sqlstate`
- `sqlstate_class`
- `serialization_failure`
- `deadlock_failure`
- `integrity_failure`
- `connection_failure`
- `error_category`
- `retry_decision`
- `retry_report`
- `require_retryable`

Run `python -m pytest -q tests/test_transaction_error_diagnostics_20261217.py`. CI pending.
Only retry a complete rolled-back transaction with replay-safe side effects; connection-invalidated errors are never automatically retried.
