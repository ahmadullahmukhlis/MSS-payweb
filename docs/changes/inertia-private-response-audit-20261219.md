# Add Inertia response security diagnostics and assertion contracts

Ten implementation operations:
- `header_tokens`
- `has_no_store`
- `has_nosniff`
- `has_inertia_vary`
- `has_cache_validators`
- `security_report`
- `security_violations`
- `assert_strict_private_page`
- `assert_private_pages`
- `assert_private_json`

Run `python -m pytest -q tests/test_inertia_private_response_audit_20261219.py`. CI pending.

Assertions inspect response headers, not browser behavior or authentication.
