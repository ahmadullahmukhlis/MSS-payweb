# Add validated security header composition and response checks

Ten operations:
- `validate_header_value`
- `hsts_value`
- `csp_value`
- `referrer_value`
- `frame_value`
- `build_headers`
- `merge_security_headers`
- `header_mismatches`
- `require_headers`
- `ConfiguredSecurityHeaders`

Run `python -m pytest -q tests/test_security_header_contracts_20261217.py`. CI pending.

Configure CSP for the actual application; HSTS should be enabled only on an HTTPS deployment. Header presence is not proof of security.
