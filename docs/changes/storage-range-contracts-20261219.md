# Add range planning and bounded range collection

- `validate_range`
- `range_length`
- `object_size`
- `range_plan`
- `suffix_range`
- `collect_range`
- `range_digest`
- `range_windows`
- `authorized_range`
- `range_report`

Test: `python -m pytest -q tests/test_storage_range_contracts_20261219.py`. CI pending.

Ranges assume seekable storage and a stable file; multi-read results are not a consistent snapshot.
