# Add bounded namespaced cache workflows

Ten operations:
- `keys`
- `contains`
- `get_many`
- `cached_many`
- `put_many`
- `forget_many`
- `require`
- `remember`
- `with_namespace`
- `lookup_report`

Run `python -m pytest -q tests/test_namespace_cache_operations_20261217.py`. CI pending.

Batch mutations and read-through are not atomic. Namespace isolation is not an authorization boundary.
