# Add cookie lifecycle policies and safe response inspection

- `validate_cookie_value`
- `validate_max_age`
- `cookie_options`
- `set_checked`
- `delete_cookie`
- `session_policy`
- `policy_report`
- `require_session_policy`
- `cookie_attributes`
- `assert_cookie_policy`

Run `python -m pytest -q tests/test_cookie_lifecycle_contracts_20261219.py`. CI pending.

Use matching cookie path/domain for deletion. Header assertions are not proof of browser behavior or session revocation.
