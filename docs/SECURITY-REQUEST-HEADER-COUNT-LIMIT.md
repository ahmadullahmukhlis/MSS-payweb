# ASGI request header resource limits

Install before application processing to reject oversized decoded ASGI request headers. Configure independent transport limits at the reverse proxy; this cannot prevent allocations performed before ASGI dispatch.

Run `pytest tests/test_security_request_header_count_limit.py`.
