# Protected server identification response policy

Strip selected identification headers emitted within the ASGI application. Headers added afterward by the application server or reverse proxy require separate configuration. This reduces incidental information exposure but is not a security boundary.

Run `pytest tests/test_security_protected_response_header_stripping.py`.
