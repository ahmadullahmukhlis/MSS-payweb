# Add bounded range inspection and multi-range reads

Ten operations:
- `validate_range`
- `range_length`
- `object_size`
- `suffix_range`
- `range_report`
- `collect_range`
- `read_suffix`
- `validate_ranges`
- `collect_ranges`
- `range_digest`

Run `python -m pytest -q tests/test_storage_range_workflows_20261217.py`. CI pending.

Multi-range reads are not a consistent snapshot; callers must stabilize the source when needed.
