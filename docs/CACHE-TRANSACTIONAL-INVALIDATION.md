# After-commit cache invalidation

Register on a short-lived session discarded at the end of the unit of work. Cache invalidation is best-effort after database commit; a crash or cache failure can leave stale data. Use bounded TTLs and a durable outbox for stronger delivery guarantees.

Run `pytest tests/test_cache_transactional_invalidation.py`.
