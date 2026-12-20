# Add strict production settings diagnostics and startup guard

Ten implementation operations:
- `is_production`
- `canonical_origin`
- `validate_origins`
- `database_scheme`
- `production_issues`
- `production_report`
- `require_production`
- `origin_changes`
- `settings_readiness`
- `StrictProductionProvider`

Run `python -m pytest -q tests/test_production_settings_contracts_20261219.py`. CI pending.

Validation is a configuration check, not a live database probe. Origin policies are not authentication.
