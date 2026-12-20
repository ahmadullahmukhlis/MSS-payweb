# Reject optional query method overrides and custom override headers

Existing middleware enhancement; stricter validation may reject malformed legacy inputs. Ten regression cases added.

Run `pytest tests/test_security_request_method_override_guard.py tests/test_security_request_method_override_guard_b59.py`.
