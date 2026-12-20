# Add password policy configuration and validation diagnostics

Ten operations:
- `character_count`
- `byte_count`
- `meets_minimum`
- `fits_byte_budget`
- `policy_description`
- `with_minimum`
- `with_byte_budget`
- `confirm`
- `require_changed`
- `validate_with_checks`

Run `python -m pytest -q tests/test_password_policy_diagnostics_20261217.py`. CI pending.
Helpers do not replace password hashing, authentication, or a breach blocklist. Never log password values.
