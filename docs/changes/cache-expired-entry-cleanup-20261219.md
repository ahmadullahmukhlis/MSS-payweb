# Add namespace-scoped expired cache previews and selected deletion

- `validate_cutoff`
- `namespace_prefix`
- `validate_keys`
- `preview_expired`
- `validate_preview`
- `preview_report`
- `execute_preview`
- `prune_result`
- `require_complete`
- `execute_report`

Test: `python -m pytest -q tests/test_cache_expired_entry_cleanup_20261219.py`. CI pending.

Trusted operator previews only. Deletion rechecks namespace and expiry; it is not a snapshot CAS.
