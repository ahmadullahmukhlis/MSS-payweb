# Add explicit no-store response policies and middleware

Ten operations:
- `no_store_headers`
- `apply_no_store_without_expiry`
- `is_no_store`
- `require_no_store`
- `strip_cache_validators`
- `private_response`
- `no_store_json`
- `no_store_redirect`
- `rewrite_headers`
- `NoStoreMiddleware`

Run `python -m pytest -q tests/test_no_store_response_contracts_20261217.py`. CI pending.

Opt-in HTTP cache policy is not an authorization mechanism and cannot control malicious caches.
