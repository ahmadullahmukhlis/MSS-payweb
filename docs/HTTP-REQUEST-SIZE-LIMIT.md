# ASGI request body size enforcement

Register RequestSizeLimit via Application.add_middleware to bound actual ASGI body bytes, including chunked requests. It buffers accepted bodies and is unsuitable for large streaming uploads. Configure reverse proxy timeouts, connection limits and smaller application-specific limits.

Run `pytest tests/test_http_request_size_limit.py`.
