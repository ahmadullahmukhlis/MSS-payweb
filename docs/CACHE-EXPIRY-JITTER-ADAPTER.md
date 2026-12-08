# Cache expiry jitter adapter

Spread expiration times for independently populated cache entries. TTL never exceeds the original lifetime and never falls below one second. This does not coordinate concurrent refreshes.

Run `pytest tests/test_cache_expiry_jitter_adapter.py`.
