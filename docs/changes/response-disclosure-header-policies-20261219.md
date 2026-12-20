# Add bounded disclosure header removal and auditing middleware

- `validate_header_names`
- `disclosure_names`
- `present_headers`
- `strip_headers`
- `header_strip_report`
- `require_absent`
- `rewrite_header_start`
- `validate_disclosure_policy`
- `StrictServerHeaderPolicy`
- `install_disclosure_policy`

Run `python -m pytest -q tests/test_response_disclosure_header_policies_20261219.py`. CI pending.

Strict policy removes only known disclosure headers, not security headers or cookies. Proxies may add headers later.
