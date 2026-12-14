# WebSocket origin enforcement middleware

Require an explicit browser origin on WebSocket connections. Origin checks mitigate cross-site browser requests but are not authentication; nonbrowser clients can forge origins. Continue to enforce channel permissions.

Run `pytest tests/test_security_websocket_origin_guard.py`.
