# Native Redis Pub/Sub

Install the redis extra. Use RedisBroadcast with a trusted Redis URL (rediss for remote TLS) and a fixed application namespace. Each subscription owns a dedicated Pub/Sub connection, waits for the subscription acknowledgement and closes on context exit.

```python
from pyweb.redis_broadcast import RedisBroadcast
bus = RedisBroadcast('redis://127.0.0.1:6379/0', namespace='my_app')
# Subscriber process:
with bus.subscribe('orders') as subscription:
    event = subscription.receive(5)
# Separate publisher process:
bus.publish('orders', {'id': 1})
```

A receive result is either None (timeout) or a dictionary containing payload, including when the payload is JSON null. Do not share a subscription across threads. The publish result is Redis's subscriber count, not delivery confirmation. This transport is ephemeral and does not replay messages or guarantee delivery; Redis logical database numbers do not isolate Pub/Sub channels. Namespace separation is not authorization. Keep Redis private with least-privilege ACLs, authorize channel access on the server and never expose Redis directly to browsers. The existing authenticated SQL WebSocket transport remains separate; bridging Redis into WebSockets and durable delivery are future work. Injected clients must use decode_responses=True and remain caller-owned. Tests include mock-client cases and a real Redis integration workflow using separate publishers and subscribers. No production load or failover claim.
