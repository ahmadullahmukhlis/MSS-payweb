# Add checked generation-tag cache access and invalidation plans

- `validate_tag`
- `normalize_tags`
- `validate_entry_ttl`
- `put_checked`
- `get_checked`
- `lookup_many`
- `invalidate_many`
- `invalidate_authorized`
- `tagged_scope`
- `tag_report`

Test: `python -m pytest -q tests/test_generation_tag_cache_policies_20261219.py`. CI pending.

Generation operations are not atomic under concurrent writers; use AtomicCache when atomic invalidation is required.
