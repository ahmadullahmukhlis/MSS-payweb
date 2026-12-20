# Add bounded event recorder assertions and checkpoint workflows

Ten operations:
- `snapshot`
- `event_names`
- `counts`
- `payloads`
- `assert_not_emitted`
- `assert_sequence`
- `assert_payload`
- `checkpoint`
- `since`
- `drain`

Run `python -m pytest -q tests/test_event_recorder_diagnostics_20261217.py`. CI pending.

Single-threaded test recorder; checkpoints are positional and invalidated by reset/drain. Use trusted payloads for deepcopy.
