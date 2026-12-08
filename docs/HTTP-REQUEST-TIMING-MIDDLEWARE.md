# ASGI request completion timing middleware

Register RequestTiming using Application.add_middleware. Supply a nonblocking, nonthrowing observer; errors from the observer propagate. Records use route templates rather than raw request paths and do not collect request bodies or headers. Timing includes application processing until return.

Run `pytest tests/test_http_request_timing_middleware.py`.
