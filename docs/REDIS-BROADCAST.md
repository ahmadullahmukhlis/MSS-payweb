# Native Redis Pub/Sub

Install the redis optional extra. Instantiate RedisBroadcast with a trusted redis:// or rediss:// URL and a namespace unique to your application. Publish JSON events to an explicitly named channel. Subscribers wait for the Redis acknowledgement before the context yields, then receive events with bounded wait times. The adapter owns its client only when it creates one, and always closes the per-consumer Pub/Sub object on exit.

```python
from pyweb.redis_broadcast import RedisBroadcast
bus = RedisBroadcast('redis://127.0.0.1:6379/0', namespace='orders')
with bus.subscribe('updates') as subscription:
    sent = bus.publish('updates', {'order_id': 42})
    event = subscription.receive(timeout=5)
bus.close()
```

Pub/Sub is ephemeral and at-most-once: disconnected subscribers miss messages, and subscriber counts do not acknowledge processing. Redis Pub/Sub is not isolated by logical database number. Use distinct namespaces, trusted Redis infrastructure and channel ACLs, with TLS in production. Application authorization is required before accepting a user subscription; the module is not a public WebSocket endpoint. Do not share a subscription across threads. The existing authenticated SQL WebSocket transport is unchanged. For durable data, use an authoritative database/outbox. CI exercises two independent Redis clients against the disposable Redis service.

The URL constructor accepts redis:// and rediss:// only; use a caller-owned injected client for other supported connection types. The integration workflow verifies isolation across namespaces and unrelated channels.
