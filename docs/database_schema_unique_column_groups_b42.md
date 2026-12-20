# Validate unique schema requirements including primary keys and partial index exclusions

Updates existing public functionality and preserves the established API for supported inputs.

```python
require_unique_groups(db,'items',[['id'],['a','b']])
```

## Regression contracts
1. primary key
2. compound
3. partial index excluded
4. nonunique index excluded
5. missing
6. unknown table
7. empty group
8. scalar group
9. duplicate column
10. empty inventory

Run `python -m pytest tests/test_database_schema_unique_column_groups.py tests/test_database_schema_unique_column_groups_b42.py`.
