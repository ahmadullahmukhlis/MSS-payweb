# Route authentication coverage assertions

Use in integration CI to check FastAPI dependency trees against known authentication callbacks. This is structural coverage only; middleware-based authentication, mounted apps and policy correctness need separate checks.

Run `pytest tests/test_security_route_authentication_audit.py`.
