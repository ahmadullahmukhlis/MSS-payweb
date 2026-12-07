# Authorized server-sent event broadcasting

Include sse_router with the existing BroadcastBus and synchronous authentication/authorization callbacks. Streams resume from Last-Event-ID, emit heartbeats, recheck access and reconnect after a bounded lifetime. Use a proxy without response buffering. This is polling-backed SSE, not Redis push.

Run `pytest tests/test_broadcast_sse_stream.py`.
