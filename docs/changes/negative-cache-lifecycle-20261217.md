# Add explicit negative cache state and refresh workflows

Ten operations:
- `cached_state`
- `is_negative`
- `is_positive`
- `remember`
- `refresh`
- `require_positive`
- `lookup_many`
- `invalidate_many`
- `state_counts`
- `with_ttls`

Run `python -m pytest -q tests/test_negative_cache_lifecycle_20261217.py`. CI pending.

Batch cache writes are sequential and not atomic; concurrent refreshes can race.
