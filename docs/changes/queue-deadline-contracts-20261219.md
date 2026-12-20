# Add bounded job deadline creation and execution policies

- `validate_timestamp`
- `deadline_after`
- `remaining_seconds`
- `deadline_payload`
- `parse_payload`
- `require_live`
- `deadline_report`
- `strict_deadline_handler`
- `dispatch_deadline`
- `deadline_batch_report`

Test: `python -m pytest -q tests/test_queue_deadline_contracts_20261219.py`. CI pending.

Deadline is admission only; running work is not interrupted.
