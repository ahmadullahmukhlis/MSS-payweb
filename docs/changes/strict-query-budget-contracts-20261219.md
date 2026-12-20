# Add strict bounded query parsing and field admission middleware

- `validate_query_budget`
- `query_metrics`
- `parse_query`
- `query_counts`
- `duplicate_query_keys`
- `require_unique_query`
- `query_status`
- `query_report`
- `StrictQueryBudget`
- `install_query_budget`

Run `python -m pytest -q tests/test_strict_query_budget_contracts_20261219.py`. CI pending.

Strict mode requires UTF-8 form-style query pairs; repeated keys may be legitimate unless uniqueness is requested. Enforce upstream URI limits separately.
