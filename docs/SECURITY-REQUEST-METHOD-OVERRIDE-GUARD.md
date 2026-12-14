# Explicit HTTP method override rejection

Use on APIs that deliberately do not support HTTP method tunneling. Rejects common method override headers before route processing. Upstream proxies and other middleware must also be configured not to rewrite methods; this does not inspect form fields.

Run `pytest tests/test_security_request_method_override_guard.py`.
