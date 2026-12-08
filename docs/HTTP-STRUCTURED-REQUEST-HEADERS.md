# Validated structured request header extraction

Use for singleton application headers with explicit validation. Duplicate header lines are rejected; intermediaries may combine headers, so validators should reject comma-separated values when inappropriate. Do not treat header presence as authentication.

Run `pytest tests/test_http_structured_request_headers.py`.
