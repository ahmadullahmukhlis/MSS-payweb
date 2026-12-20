# Fix ORM projections to preserve query limits and validate public fields

Updates existing public functionality and preserves the established API for supported inputs.

```python
project(query.limit(10),'id','name')
```

## Regression contracts
1. limit preserved
2. zero limit
3. offset preserved
4. scope preserved
5. soft delete scope
6. with trashed
7. max rows
8. hidden field
9. duplicate field
10. invalid field type

Run `python -m pytest tests/test_orm_query_projection_records.py tests/test_orm_query_projection_records_b42.py`.
