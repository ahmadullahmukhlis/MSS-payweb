# Bounded named URL cache with route invalidation

Construct NamedUrls after app startup to cache named path resolution. Top-level route changes invalidate entries; call invalidate after nested router or converter changes. This does not serialize routes to disk or cache authentication-dependent URLs.

Run `pytest tests/test_routing_named_url_cache.py`.
