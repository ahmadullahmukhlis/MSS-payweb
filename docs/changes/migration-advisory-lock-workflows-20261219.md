# Add deterministic migration advisory lock identities and bounded transactional execution

- `validate_lock_name`
- `lock_identity`
- `lock_plan`
- `named_migration_lock`
- `migration_locks`
- `execute_locked`
- `validate_steps`
- `execute_steps`
- `lock_plan_report`
- `require_lock_separation`

Test: `python -m pytest -q tests/test_migration_advisory_lock_workflows_20261219.py`. CI pending.

PostgreSQL transaction-scoped advisory locks only. All competing callers must use the same identities; no fencing guarantee. Callbacks must not commit or roll back the supplied transaction and must use transactional database operations. Mock tests do not prove live PostgreSQL behavior.
