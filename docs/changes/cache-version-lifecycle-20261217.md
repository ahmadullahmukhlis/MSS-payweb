# Add versioned cache namespaces and batch operations

Runtime operations:
- `with_version`
- `with_namespace`
- `keys`
- `get_many`
- `put_many`
- `forget_many`
- `contains`
- `missing`
- `get_previous`
- `promote_previous`

Run `python -m pytest -q tests/test_cache_version_lifecycle_20261217.py`. CI pending.

Batch operations are sequential, not atomic. Promotion is intended for explicit compatibility migration and is not a compare-and-set operation. The backing cache must preserve caller-provided miss defaults.
