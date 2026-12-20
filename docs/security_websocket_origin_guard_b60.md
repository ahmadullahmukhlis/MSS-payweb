# Validate WebSocket origin configuration and reject ambiguous authorities

Origin matching normalizes ASCII hostname case and default ports. Origin checks do not replace WebSocket authentication.

Ten regression cases added.

Run `pytest tests/test_security_websocket_origin_guard.py tests/test_security_websocket_origin_guard_b60.py`.
