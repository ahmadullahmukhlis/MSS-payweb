# Add reflected column length policies and migration risk reports

Ten implementation operations:
- `length_inventory`
- `validate_lengths`
- `length_risk_mismatches`
- `bounded_columns`
- `unbounded_columns`
- `narrowing_columns`
- `widening_columns`
- `length_risk_report`
- `require_no_narrowing`
- `require_length_risk_report`

Run `python -m pytest -q tests/test_migration_length_contracts_20261219.py`. CI pending.

Reflected lengths depend on database dialect; these checks do not verify actual stored values or perform DDL.
