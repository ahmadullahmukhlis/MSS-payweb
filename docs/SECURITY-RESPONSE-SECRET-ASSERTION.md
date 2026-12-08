# Response secret exposure regression checks

Use synthetic markers in integration tests to detect literal leakage in response bodies and headers. Does not detect transformed or encoded secrets.

Run `pytest tests/test_security_response_secret_assertion.py`.
