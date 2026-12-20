# Reject malformed encoding values and optionally require explicit identity

Explicit identity is opt-in and should only be used for controlled client contracts.

Ten regression cases added.

Run `pytest tests/test_security_request_content_encoding_policy.py tests/test_security_request_content_encoding_policy_b59.py`.
