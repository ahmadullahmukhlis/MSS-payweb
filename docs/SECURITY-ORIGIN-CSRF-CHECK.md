# Explicit browser origin verification

Apply to browser mutation endpoints requiring Origin. Rejects absent origins, so nonbrowser clients need separate endpoints. Use alongside the existing session CSRF token mechanism.

Run `pytest tests/test_security_origin_csrf_check.py`.
