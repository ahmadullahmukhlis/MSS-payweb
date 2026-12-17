# Add strict queue admission preparation and bounded batch dispatch

Ten operations:
- `validate_request`
- `encode_payload`
- `payload_size`
- `remaining_payload_bytes`
- `prepare_dispatch`
- `dispatch_checked`
- `prepare_batch`
- `dispatch_batch`
- `batch_report`
- `with_payload_budget`

Run `python -m pytest -q tests/test_queue_admission_workflows_20261217.py`. CI pending.
Batch writes are sequential, not atomic without suitable caller-managed transactions. Authorization is checked again before dispatch.
