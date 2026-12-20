# Add stale cache record validation and lease-guarded refresh workflows

- `validate_lifetimes`
- `validate_record`
- `record_status`
- `read_checked`
- `put_checked`
- `remaining_lifetime`
- `refresh_locked`
- `refresh_or_stale`
- `lookup_many`
- `freshness_report`

Test: `python -m pytest -q tests/test_stale_cache_refresh_workflows_20261219.py`. CI pending.

Use shared locks and trusted records; stale fallback must not be used for sensitive authorization decisions.
