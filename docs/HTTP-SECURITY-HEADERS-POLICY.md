# Explicit ASGI security headers policy

Install middleware explicitly. Enable HSTS only on HTTPS-only deployments and select an application-specific CSP. This policy overwrites its configured headers; it does not replace CSRF or authentication controls.

Run `pytest tests/test_http_security_headers_policy.py`.
