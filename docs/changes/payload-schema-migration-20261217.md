# Add versioned cache payload inspection and explicit migration

Ten operations:
- `pack`
- `payload_version`
- `contains`
- `with_version`
- `get_many`
- `put_many`
- `forget_many`
- `versions`
- `stale_keys`
- `migrate`

Run `python -m pytest -q tests/test_payload_schema_migration_20261217.py`. CI pending.
Migration and batch operations are sequential, not atomic; callers must coordinate concurrent writers.
