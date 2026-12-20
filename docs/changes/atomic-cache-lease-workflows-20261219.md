# Add atomic cache lease scopes and bounded tagged cache operations

- `validate_names`
- `lease_key`
- `require_lock`
- `hold_many`
- `require_renewal`
- `tag_selection`
- `tagged_lookup`
- `tagged_put_many`
- `tagged_forget_many`
- `run_locked`

Test: `python -m pytest -q tests/test_atomic_cache_lease_workflows_20261219.py`. CI pending.

Locks can expire; no fencing or atomic multi-lock guarantee. Tagged bulk operations are not atomic.
