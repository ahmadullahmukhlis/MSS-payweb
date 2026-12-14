# MSS PyWeb MongoDB

Build with `python -m build packages/mongodb`, then install this wheel with the matching core distribution. PyMongo is a required dependency. The public API exposes existing tenant-scoped scalar and strict-schema nested document layouts, immutable query filtering, bounded aggregates, keyset pagination, and optimistic atomic updates.

Derive tenant identities on the server. Configure field allowlists, nested schemas and authorization before accessing a collection; create appropriate indexes. Scalar and nested documents have different layouts and should use separate collections unless you implement an explicit migration. For example:

```python
from mss_pyweb_mongodb import Documents, Query, increment

records = Documents(collection, authenticated_tenant, fields=["amount", "status"])
records.ensure_indexes()
page = Query(records).where("status", "eq", "active").page()
updated = increment(records, record_id, expected_version, {"amount": 1}, allowed={"amount"})
```

Check optimistic-version results and authorize each mutation. Real MongoDB and concurrency verification remain required. No publication or full Laravel package parity is claimed.
