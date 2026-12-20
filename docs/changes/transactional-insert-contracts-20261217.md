# Add transactional insert preparation and bounded batch contracts

Ten operations:
- `validate_row_budget`
- `mapped_fields`
- `validate_fields`
- `prepare_rows`
- `row_field_counts`
- `require_unique_field`
- `prepare_insert_report`
- `insert_checked`
- `insert_unique_rows`
- `insert_report`

Run `python -m pytest -q tests/test_transactional_insert_contracts_20261217.py`. CI pending.
The caller controls commit/rollback; uniqueness within the batch does not replace database constraints.
