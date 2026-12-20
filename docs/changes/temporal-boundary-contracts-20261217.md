# Add temporal boundary and elapsed time validation rules

Ten operations:
- `on_or_before`
- `on_or_after`
- `date_exclusive`
- `day_distance`
- `elapsed_seconds`
- `instant_on_or_before`
- `instant_on_or_after`
- `minimum_span`
- `duration_between`
- `maximum_age`

Run `python -m pytest -q tests/test_temporal_boundary_contracts_20261217.py`. CI pending.
