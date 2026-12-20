# Extend Telescope SLO reports with method selection and minimum sample gates

Existing module enhancement; use trusted application callbacks.

```python
request_slo(db,route='/api/orders',method='GET',minimum_samples=100)
```

## Regression contracts
1. time scope
2. bad count
3. good count
4. method filter
5. post filter
6. minimum samples
7. target met
8. basis points
9. empty
10. invalid method

Run `python -m pytest tests/test_telescope_slo_b45.py`.
