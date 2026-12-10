# HTTPS-only production request guard

Install behind a correctly configured trusted TLS proxy or direct HTTPS server. Uses ASGI scheme, never arbitrary forwarded headers. Keep exemptions minimal and free of sensitive data; TLS termination must be configured independently.

Run `pytest tests/test_deployment_proxy_https_enforcement.py`.
