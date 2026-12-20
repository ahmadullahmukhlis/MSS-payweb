# Add strict private cache path policies and response auditing

- `validate_prefix`
- `normalize_prefixes`
- `matching_prefixes`
- `is_sensitive`
- `private_headers`
- `protect_start`
- `cache_report`
- `require_private_headers`
- `StrictSensitiveCachePolicy`
- `install_private_cache`

Run `python -m pytest -q tests/test_private_cache_path_policies_20261219.py`. CI pending.

Opt-in policy; configure decoded ASGI path prefixes and upstream cache rules. No guarantee of cache eviction.
