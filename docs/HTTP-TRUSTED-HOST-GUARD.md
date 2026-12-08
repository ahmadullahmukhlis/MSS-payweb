# Explicit host allowlist middleware

Install the host guard on Application before serving traffic. Configure public hostnames explicitly and ensure the reverse proxy handles forwarded headers safely. This delegates matching to Starlette; it does not enforce TLS.

Run `pytest tests/test_http_trusted_host_guard.py`.
