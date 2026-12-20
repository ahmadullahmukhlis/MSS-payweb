# Add bounded copy planning, integrity checking and reporting

Ten operations:
- `validate_copy_budget`
- `validate_copy_paths`
- `source_size`
- `copy_path_plan`
- `checked_chunks`
- `copy_checked`
- `copy_with_manifest`
- `copy_expected`
- `compare_objects`
- `copy_verified`

Run `python -m pytest -q tests/test_bounded_copy_workflows_20261217.py`. CI pending.

The storage backend must consume streams fully and discard partial writes on failure. Post-write verification does not undo a failed write.
