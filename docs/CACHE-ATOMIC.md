# Atomic cache locks and tags

Use the optional redis dependency and an application-owned Redis client. AtomicCache(client, namespace='app') exposes lock(name, ttl), hold(name, ttl) and tags(*names). Lock acquisition is nonblocking: lock returns a handle or None; hold raises LockUnavailable if acquisition fails. Handles release and renew only if their ownership token matches the current Redis value. Context cleanup also runs when the callback raises.

    cache = AtomicCache(redis_client, namespace='orders')
    with cache.hold('reconcile', ttl=30):
        reconcile_idempotently()

    cache.tags('orders', 'user-7').put('summary', {'total': 10}, ttl=120)
    cache.tags('orders').flush()

Tagged entries are identified by a canonical set of tags plus the entry key. Flushing ANY tag invalidates all entries sharing that tag by rotating a random generation. Lua operations make generation reads/writes atomic. Old entries expire normally, with no key scanning or eager deletion. Missing or evicted generations invalidate prior values instead of restoring them. Tag generation keys themselves persist; use bounded trusted tag cardinality and plan namespace retirement. All keys in one namespace share one Redis Cluster hash slot. Redis Cluster and failover behavior still require deployment-specific testing.

Locks are leases, not fencing tokens: expiration, pauses or failover may permit another holder to run while earlier work is still active. Use idempotency and database constraints for critical operations, keep lease time appropriate, and do not rely on cache locks as payment correctness guarantees. No automatic renewal or blocking wait. This does not replace existing local/SQL cache drivers and does not claim all Laravel cache methods.

Reference: https://laravel.com/docs/13.x/cache . Unit tests and disposable Redis integration are included.
