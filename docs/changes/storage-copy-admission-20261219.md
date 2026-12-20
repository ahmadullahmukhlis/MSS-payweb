# Add bounded copy preparation and verified copy workflows

- `validate_copy_limit`
- `copy_paths`
- `source_size`
- `copy_plan`
- `require_copy_plan`
- `copy_checked`
- `copy_authorized`
- `copy_batch_plan`
- `copy_batch_report`
- `copy_digest`

Test: `python -m pytest -q tests/test_storage_copy_admission_20261219.py`. CI pending.

Size preflight is advisory; put_stream must enforce atomicity and byte limits. Batch plans do not execute.
