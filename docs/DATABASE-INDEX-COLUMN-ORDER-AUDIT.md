# Database composite index column order audit

Audit explicit reflected index column sequences before deployment. Primary keys, expression indexes and implicit unique indexes may require separate inspection. Does not change schema.

Run `pytest tests/test_database_index_column_order_audit.py`.
