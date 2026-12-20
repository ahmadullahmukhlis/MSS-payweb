# Support bounded multi-page broadcast assertions and explicit count checks

Existing API enhancement.

```python
assert_broadcast_count(bus,'orders',count=2)
```

## Regression contracts
1. empty
2. multi page
3. late match
4. cursor
5. missing
6. zero
7. count
8. wrong count
9. budget
10. exact page

Run `pytest tests/test_testing_broadcast_contract.py tests/test_testing_broadcast_contract_b50.py`.
