# Add bounded collection validation and field diagnostics

Ten operations:
- `validate_count`
- `bounded_duplicate_indices`
- `missing_keys`
- `unexpected_keys`
- `key_report`
- `matching_indices`
- `exact_match_count`
- `partition_items`
- `require_unique_by`
- `validate_records`

Run `python -m pytest -q tests/test_collection_validation_contracts_20261217.py`. CI pending.
