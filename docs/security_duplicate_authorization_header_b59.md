# Reject malformed and oversized authorization headers

Existing middleware enhancement; stricter validation may reject malformed legacy inputs. Ten regression cases added.

Run `pytest tests/test_security_duplicate_authorization_header.py tests/test_security_duplicate_authorization_header_b59.py`.
