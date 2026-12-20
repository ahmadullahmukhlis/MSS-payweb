# Add canonical credentialed CORS allowlist and middleware configuration

- `canonical_origin`
- `normalize_origins`
- `origin_allowed`
- `require_origin`
- `validate_methods`
- `validate_headers`
- `cors_options`
- `install_credentialed_cors`
- `origin_changes`
- `cors_report`

Run `python -m pytest -q tests/test_credentialed_cors_contracts_20261219.py`. CI pending.

CORS does not authenticate or prevent CSRF. Install once at startup with explicit trusted origins.
