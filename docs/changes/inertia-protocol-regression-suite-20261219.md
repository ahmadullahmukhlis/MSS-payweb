# Add response envelope, redirect and partial-navigation regression assertions

- `validate_page_envelope`
- `strict_page`
- `request_headers`
- `partial_headers`
- `assert_exact_props`
- `assert_history`
- `assert_location`
- `assert_redirect`
- `get_page`
- `page_report`

Test: `python -m pytest -q tests/test_inertia_protocol_regression_suite_20261219.py`. CI pending.

In-process protocol assertions are not proof of browser behavior or encryption. Use isolated test clients.
