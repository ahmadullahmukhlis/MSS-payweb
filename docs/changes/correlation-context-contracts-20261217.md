# Add request correlation validation and scoped propagation

Ten operations:
- `validate_request_id`
- `new_request_id`
- `incoming_request_id`
- `select_request_id`
- `current_request_id`
- `correlation_scope`
- `correlation_headers`
- `require_request_id`
- `run_correlated`
- `run_correlated_async`

Run `python -m pytest -q tests/test_correlation_context_contracts_20261217.py`. CI pending.

IDs are diagnostic labels, not credentials. Only trust incoming IDs from a trusted boundary.
