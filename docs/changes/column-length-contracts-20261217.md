# Add column length inventory and migration narrowing checks

Ten operations:
- `length_inventory`
- `declared_lengths`
- `unspecified_lengths`
- `length_mismatches`
- `length_changes`
- `shortened_columns`
- `newly_bounded_columns`
- `validate_text_lengths`
- `length_report`
- `require_length_report`

Run `python -m pytest -q tests/test_column_length_contracts_20261217.py`. CI pending.
Text checks count characters, not database-specific encoded bytes. Unspecified lengths do not imply unlimited storage.
