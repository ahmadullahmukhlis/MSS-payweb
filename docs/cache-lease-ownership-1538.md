# cache-lease-ownership

Process-local lease ownership with token-checked renewal and release. Callers supply consistent aware timestamps. This is not a distributed lock or a fencing mechanism.

Import from `pyweb.cache_lease_ownership`. Run `python -m pytest tests/test_cache_lease_ownership_1538.py`.
