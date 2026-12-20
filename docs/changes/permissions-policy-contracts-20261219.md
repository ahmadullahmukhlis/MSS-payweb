# Add restrictive browser permissions policies and header assertions

- `validate_features`
- `disabled_policy`
- `parse_disabled_policy`
- `merge_disabled`
- `apply_policy`
- `policy_features`
- `missing_features`
- `require_disabled`
- `policy_report`
- `StrictPermissionsPolicy`

Run `python -m pytest -q tests/test_permissions_policy_contracts_20261219.py`. CI pending.

Supports disabled-only policies; browser support varies. Do not use this parser for arbitrary allowlists.
