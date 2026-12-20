# Expose bounded dependency deployment and rollback plans

- Creation order
- Reverse drop order
- Parent inventory
- Deferred key inventory
- Exclude deferred edges from immediate dependencies
- Empty metadata
- Self-reference handling
- Table budget
- Edge budget
- Budget type validation

Run `python -m pytest tests/test_b69_database_schema_table_dependency_order.py -q`. Tests added; execution pending CI.
