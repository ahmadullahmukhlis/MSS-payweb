# Audit nested mounted API routes with bounded dependency traversal

This is a static dependency audit, not proof of effective authorization; mounted apps are inspected only when requested.

Ten regression cases added.

Run `pytest tests/test_security_route_authentication_audit.py tests/test_security_route_authentication_audit_b60.py`.
