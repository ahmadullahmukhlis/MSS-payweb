# Add numeric declaration inventories and precision reduction diagnostics

Ten implementation operations:
- `validate_precision`
- `precision_inventory`
- `validate_contract`
- `integer_digits`
- `precision_mismatches`
- `scale_reductions`
- `integer_reductions`
- `precision_risk_report`
- `require_no_reductions`
- `require_precision_risk_report`

Run `python -m pytest -q tests/test_migration_numeric_contracts_20261219.py`. CI pending.

Precision reductions describe declarations, not observed data loss. Dialects may not enforce reflected limits.
