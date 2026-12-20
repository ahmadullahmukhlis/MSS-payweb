# Add cache recording snapshots and exact operation sequence assertions

Existing API enhancement for test environments.

```python
cache.assert_sequence([('put','key'),('get','key')])
```

## Regression contracts
1. snapshot
2. empty
3. sequence
4. wrong order
5. reset
6. limit
7. value copy
8. zero count
9. invalid count
10. invalid sequence

Run `pytest tests/test_testing_cache_recording_adapter.py tests/test_testing_cache_recording_adapter_b49.py`.
