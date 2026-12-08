# Negative lookup caching adapter

Use dedicated cache keys for lookups that can return None. Negative entries have a shorter configurable TTL and explicit invalidation. This does not prevent cache stampedes or replace authorization.

Run `pytest tests/test_cache_explicit_negative_lookup.py`.
