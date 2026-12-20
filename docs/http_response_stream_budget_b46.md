# Add chunk-count budgets and deterministic sync and async stream cleanup

Existing module enhancement; review stricter validation boundaries.

```python
bounded_chunks(source,max_bytes=1048576,max_chunks=1000)
```

## Regression contracts
1. exact bytes
2. empty
3. chunk cap
4. byte cap
5. wrong type
6. sync cleanup
7. async exact
8. async chunk cap
9. async byte cap
10. invalid budget

Run `python -m pytest tests/test_http_response_stream_budget.py tests/test_http_response_stream_budget_b46.py`.
