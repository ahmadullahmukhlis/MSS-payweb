# Add bounded dead-letter metadata inspection and confirmed replay

Ten operations:
- `metadata_page`
- `page_report`
- `iter_metadata_pages`
- `handler_counts`
- `attempt_counts`
- `high_attempt_ids`
- `inspect_report`
- `validate_replay_ids`
- `replay_confirmed`
- `replay_report`

Run `python -m pytest -q tests/test_deadletter_diagnostics_20261217.py`. CI pending.
Operator authorization is required at the caller boundary. Replay confirmation is not authorization; retries may have side effects. Reports omit raw errors.
