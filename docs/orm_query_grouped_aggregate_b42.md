# Fix grouped ORM counts to retain ordered limited scopes and mapped aliases

Updates existing public functionality and preserves the established API for supported inputs.

```python
grouped_count(query.order_by('id').limit(100),'kind')
```

## Regression contracts
1. mapped alias
2. null group
3. soft delete
4. include deleted
5. ordered limit
6. offset scope
7. zero limit
8. filtered
9. group budget
10. hidden field

Run `python -m pytest tests/test_orm_query_grouped_aggregate.py tests/test_orm_query_grouped_aggregate_b42.py`.
