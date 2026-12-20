# Add listener observation summaries and bounded recorder

Ten operations:
- `validate_outcome`
- `validate_outcomes`
- `event_counts`
- `outcome_counts`
- `failed_events`
- `mean_seconds`
- `slow_listeners`
- `outcome_report`
- `event_reports`
- `OutcomeRecorder`

Run `python -m pytest -q tests/test_listener_outcome_contracts_20261217.py`. CI pending.

Reports cover bounded samples, not all traffic. Recorder is single-threaded or requires external synchronization.
