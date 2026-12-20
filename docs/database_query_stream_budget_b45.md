# Extend database streaming with optional cooperative cancellation and exact row limits

Existing module enhancement; review stricter validation boundaries when upgrading.

```python
stream_rows(session,statement,max_rows=1000,cancelled=stop_requested)
```

## Regression contracts
1. rows
2. exact limit
3. exceed close
4. initial cancel
5. mid cancel
6. close generator
7. bad callback
8. invalid batch
9. invalid cap
10. sqlite

Run `python -m pytest tests/test_database_query_stream_budget.py tests/test_database_query_stream_budget_b45.py`.
