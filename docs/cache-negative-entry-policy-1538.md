# cache-negative-entry-policy

Represent bounded negative cache entries separately from successful null values. Never cache authorization failures using this policy. Backend storage, tenant isolation and invalidation are caller responsibilities.

Import from `pyweb.cache_negative_entry_policy`. Run `python -m pytest tests/test_cache_negative_entry_policy_1538.py`.
