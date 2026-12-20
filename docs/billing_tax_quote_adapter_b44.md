# Bound tax provider quotes and validate line identities before provider calls

Existing module enhancement; review stricter input validation when upgrading.

```python
quote_tax(provider,'USD',lines,jurisdiction='region',maximum_total_minor=100000)
```

## Regression contracts
1. normalized currency
2. total
3. zero tax
4. duplicate
5. invalid identity
6. blank tax code
7. net budget no call
8. total budget
9. provider boolean
10. inventory

Run `python -m pytest tests/test_billing_tax_quote_adapter.py tests/test_billing_tax_quote_adapter_b44.py`.
