# Add strict conditional write parsing and precondition diagnostics

Ten operations:
- `validate_strong_etag`
- `parse_if_match`
- `strong_match`
- `if_match_satisfied`
- `precondition_status`
- `require_strict_if_match`
- `if_none_match_satisfied`
- `require_if_none_match`
- `etag_for_bytes`
- `conditional_write_report`

Run `python -m pytest -q tests/test_strong_etag_write_contracts_20261217.py`. CI pending.

These helpers validate preconditions, not atomic writes; use a transaction or compare-and-set.
