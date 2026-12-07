# validation-numeric

Opt-in APIs in `pyweb.validation_numeric`. Numeric validation rejects binary floats; text normalization can change meaning and must not be used blindly for identifiers; retry policy does not establish operation idempotency.

- `number`
- `positive`
- `negative`
- `nonnegative`
- `integral`
- `even`
- `odd`
- `multiple_of`
- `greater_than`
- `less_than`
- `in_interval`
- `decimal_places`

Run `python -m pytest -q tests/test_validation_numeric.py`.
