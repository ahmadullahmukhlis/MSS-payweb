# Add queue dispatch recorder inspection and assertions

Ten operations:
- `snapshot`
- `matching`
- `dispatch_count`
- `payloads`
- `assert_not_dispatched`
- `assert_payload`
- `assert_delayed`
- `assert_sequence`
- `remaining_capacity`
- `drain`

Run `python -m pytest -q tests/test_queue_dispatch_assertions_20261217.py`. CI pending.
