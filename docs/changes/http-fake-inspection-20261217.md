# Add HTTP service fake request assertions and scripted responses

Ten implemented operations:
- `request_count`
- `matching_requests`
- `assert_requested`
- `assert_not_requested`
- `last_request`
- `assert_header`
- `assert_json`
- `assert_sequence`
- `respond_sequence`
- `clear_requests`

Run `python -m pytest -q tests/test_http_fake_inspection_20261217.py`. CI pending.
