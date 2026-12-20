# Support exact safe-method audits and detect mounted API method drift

This audits declared API route methods, not proxy behavior or actual authorization.

Ten regression cases added.

Run `pytest tests/test_security_route_method_audit.py tests/test_security_route_method_audit_b60.py`.
