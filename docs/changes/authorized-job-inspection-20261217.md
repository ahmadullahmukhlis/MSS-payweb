# Add authorized job metadata inspection and bounded payload diagnostics

Ten operations:
- `inspect_jobs`
- `job_exists`
- `job_state`
- `job_attempts`
- `job_ready`
- `job_state_counts`
- `job_payload_size`
- `select_payload_fields`
- `inspect_job_report`
- `require_visible_job`

Run `python -m pytest -q tests/test_authorized_job_inspection_20261217.py`. CI pending.
All access requires an explicit authorization callback; payload size and field selection require payload-access authorization supplied by the caller. Batch inspection is not a consistent snapshot.
