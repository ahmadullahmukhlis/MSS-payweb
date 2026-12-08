# Optimistic concurrency for mapped records

Use update_versioned in an existing database transaction with an explicitly allowed field set and a mapped integer version column. A false result indicates missing row or stale version. This direct SQL update does not apply model observers, tenant scopes or authorization automatically; authorize the record first.

Run `pytest tests/test_orm_optimistic_versioning.py`.
