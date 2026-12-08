# Retry-safe HTTP method policy

Use when implementing an explicit outbound retry policy. Provider idempotency means a verified provider contract and stable key, not merely a user-supplied header. Existing ServiceHttp retry behavior is unchanged.

Run `pytest tests/test_http_request_idempotent_method_policy.py`.
