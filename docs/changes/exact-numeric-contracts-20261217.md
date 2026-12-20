# Add exact numeric boundary and increment validation

Ten operations:
- `nonzero`
- `nonpositive`
- `at_least`
- `at_most`
- `exclusive_interval`
- `within_tolerance`
- `step_from`
- `significant_digits`
- `integer_between`
- `exact_scale`

Run `python -m pytest -q tests/test_exact_numeric_contracts_20261217.py`. CI pending.
Significant digits count the coefficient as supplied, including trailing decimal zeros. Use bounded input lengths for untrusted exact numeric strings.
