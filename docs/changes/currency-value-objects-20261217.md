# Add immutable currency-aware minor-unit money operations

Ten implemented behaviors:

- Parse decimal amounts into currency-aware value
- Expose decimal amount
- Add compatible money
- Subtract compatible money
- Negate amount
- Reject cross-currency comparison
- Allocate without losing minor units
- Rescale monetary amounts
- Serialize currency and scale
- Restore a strict money document

Run `python -m pytest -q tests/test_currency_value_objects_20261217.py`.
