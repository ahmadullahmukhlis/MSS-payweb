# Add OAuth scope consent inspection and least privilege contracts

Ten operations:
- `allowed_scopes`
- `default_scopes`
- `denied_scopes`
- `missing_scopes`
- `restrict`
- `scope_string`
- `consent_report`
- `require_scopes`
- `narrow_grant`
- `scope_change`

Run `python -m pytest -q tests/test_oauth_scope_consent_inspection_20261217.py`. CI pending.
These helpers inspect scope sets; the server must authenticate tokens and enforce resource authorization separately.
