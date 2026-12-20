# Add bounded header sizing and per-field ASGI request limits

- `validate_budget`
- `header_size`
- `header_metrics`
- `budget_report`
- `header_names`
- `header_counts`
- `require_header_budget`
- `header_budget_dependency`
- `StrictHeaderBudget`
- `install_header_budget`

Run `python -m pytest -q tests/test_request_header_budget_contracts_20261219.py`. CI pending.

Metrics estimate ASGI header bytes, not wire framing; enforce upstream limits separately.
