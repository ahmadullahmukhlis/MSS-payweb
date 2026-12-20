# Add strict protected cookie parsing and ambiguity checks

- `validate_names`
- `cookie_entries`
- `cookie_counts`
- `duplicate_cookies`
- `protected_value`
- `protected_cookies`
- `require_cookies`
- `cookie_report`
- `strict_cookie_guard`
- `read_protected_cookie`

Run `python -m pytest -q tests/test_protected_cookie_parsing_20261219.py`. CI pending.

Strict parser accepts ASCII cookie fields and unquoted protected values. Never log returned credentials. Does not authenticate sessions.
