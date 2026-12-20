# Add bounded bulk cache lookup and warming workflows

Ten operations:
- `validate_keys`
- `cached_entries`
- `missing_keys`
- `lookup_report`
- `load_checked`
- `require_cached`
- `put_many`
- `forget_many`
- `refresh_many`
- `warm_report`

Run `python -m pytest -q tests/test_bulk_cache_workflows_20261217.py`. CI pending.

Batch cache writes are sequential and not atomic; concurrent refreshes can race.
