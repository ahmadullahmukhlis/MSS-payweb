# validation-temporal

Opt-in APIs in `pyweb.validation_temporal`.

Gregorian calendar; leap-day age uses March 1 in non-leap years, not jurisdiction-specific legal age.

- `valid_date`
- `valid_instant`
- `before_date`
- `after_date`
- `date_between`
- `before_instant`
- `after_instant`
- `instant_between`
- `minimum_age`
- `weekday_allowed`
- `max_span`
- `within_seconds`

Run `python -m pytest -q tests/test_validation_temporal.py`.
