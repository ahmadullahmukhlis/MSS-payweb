# Reject ambiguous security cookies

Install on session-authenticated routes before interpreting protected cookies. Rejects duplicate named cookies, including repeated header lines. Does not authenticate cookie values.

Run `pytest tests/test_security_cookie_duplicate_guard.py`.
