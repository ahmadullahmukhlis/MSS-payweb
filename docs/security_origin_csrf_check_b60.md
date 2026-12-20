# Harden CSRF origin normalization and explicitly control HTTP development origins

HTTPS-only configuration is opt-in for compatibility. Safe HTTP methods must not mutate state.

Ten regression cases added.

Run `pytest tests/test_security_origin_csrf_check.py tests/test_security_origin_csrf_check_b60.py`.
