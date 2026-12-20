# Add managed root-transaction invalidation plans and reporting

Ten operations:
- `normalize_keys`
- `merge_keys`
- `require_root`
- `plan_invalidation`
- `plan_is_current`
- `apply_keys`
- `retry_failed_keys`
- `require_invalidation`
- `managed_invalidation`
- `invalidation_status`

Run `python -m pytest -q tests/test_cache_commit_invalidation_scope_20261217.py`. CI pending.

Keep the managed context open through the root commit; removal occurs outside event dispatch. Invalidation failures are reported after commit, not rolled back. This is not a durable outbox.
