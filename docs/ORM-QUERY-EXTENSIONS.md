# Query extensions

All methods operate on the existing Query facade and preserve root model query scopes and soft-delete filtering.

```python
q = Product.query(session)
q.where_not_in("id", [1, 2])
q.where_not_between("price", 10, 20)
q.where_like("name", "apple%", insensitive=True)
q.order_by("id").offset(10).limit(10).get()
q.reorder("price", descending=True)
q.where("id", 1).first_or_fail()
q.where("id", 1).sole()
q.order_by("id").value("price")
q.distinct_values("name")
q.aggregate("price", "sum")
q.where("id", 1).bulk_update({"price": 20}, allowed=("price",))
q.where("id", 1).bulk_delete()
```

Aggregates support sum, avg, min and max. Empty aggregates and scalar lookups may return None. Use deterministic ordering for offset and scalar selection. LIKE wildcard semantics follow the database.

Bulk operations are deliberately limited to 500 selected identities, single-table models and single-column primary keys. They do not invoke instance hooks and reject pagination. They require a caller-managed transaction and explicit application authorization. The selection and mutation are separate statements: concurrent changes may require stronger transaction isolation or explicit locking; do not use this as a tenant authorization boundary. Bulk deletion follows soft-delete semantics unless force=True. SQL dialect differences and external database behavior need integration testing.

Run: python -m pytest -q tests/test_query_extensions.py
