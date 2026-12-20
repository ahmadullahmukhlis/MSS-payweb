# Enforce exact storage byte ranges and optional read budgets

Existing module enhancement; callers retain authorization responsibility.

```python
read_range(storage,'file',0,99,max_bytes=100)
```

## Regression contracts
1. range
2. chunks
3. single
4. outside
5. negative
6. boolean
7. budget
8. exact budget
9. oversized read
10. close early

Run `python -m pytest tests/test_storage_bounded_range_reader.py tests/test_storage_bounded_range_reader_b43.py`.
