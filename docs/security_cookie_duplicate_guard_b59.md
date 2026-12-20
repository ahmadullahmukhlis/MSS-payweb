# Bound protected cookie inventories and reject ambiguous cookie names

Cookie names remain case-sensitive. The limit covers all Cookie header value bytes and does not replace a general header budget.

Ten regression cases added.

Run `pytest tests/test_security_cookie_duplicate_guard.py tests/test_security_cookie_duplicate_guard_b59.py`.
