# Explicit permission scope boundary

Enforce explicit application permissions loaded from a trusted database policy. This is not OAuth token scope verification; mutation services must recheck permissions within their transaction.

Run `pytest tests/test_security_authorization_scope_boundary.py`.
