# Bounded database cache namespace pruning

Use for bounded cleanup of an explicitly configured DatabaseCache namespace. Escapes SQL wildcard characters and preserves unexpired entries. Namespace names must be trusted and mutually exclusive; do not nest namespaces with colon separators.

Run `pytest tests/test_database_cache_namespace_pruning.py`.
