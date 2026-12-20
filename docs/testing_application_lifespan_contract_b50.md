# Add application lifespan state contracts with deterministic startup validation

Existing API enhancement.

```python
async with test_lifespan(app,expected_state={'ready':True}):
    pass
```

## Regression contracts
1. legacy
2. match
3. subset
4. missing
5. mismatch
6. non mapping
7. empty
8. bad expected
9. bad keys
10. cleanup on failure

Run `pytest tests/test_testing_application_lifespan_contract.py tests/test_testing_application_lifespan_contract_b50.py`.
