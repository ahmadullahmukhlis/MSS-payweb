# Read-only WebSocket broadcasting

Mount the optional router with a trusted origin allowlist and an application channel policy:

```python
from pyweb.websocket_broadcast import websocket_router
app.include_router(websocket_router(broadcasts, auth, authorize_channel,
    origins=['https://app.example']), prefix='/api')
```

Clients first authenticate via the existing browser session API, then connect to wss://app.example/api/broadcast/ws/orders?after=0 from an allowed origin. Events are JSON batches with id and payload. Retain the last processed ID and reconnect with after. The same SQL bus remains available for HTTP polling. Session validity and channel policy are checked before acceptance and every batch. The socket is receive-only; any client message closes it. Use TLS and set ASGI/proxy frame size and connection limits. No bearer tokens in query strings. Connection caps are per process and maximum lifetime defaults to 15 minutes.

This is SQL polling transported over WebSockets, not Redis pub/sub or a Pusher-compatible server. Cursor delivery is best effort: concurrent database commits may become visible out of ID order, and retention may remove old events. It is not an exactly-once durable consumer protocol. Reconcile critical state using authoritative API reads. Authorization can change between the final check and delivery, as with ordinary HTTP requests. Do not publish secrets into shared channels. No real network load benchmark yet. Tests cover cursor behavior, origin and channel checks, policy revocation and read-only behavior.
