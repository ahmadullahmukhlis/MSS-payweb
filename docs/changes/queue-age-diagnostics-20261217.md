# Add pending queue age thresholds and bounded backlog reports

Ten operations:
- `validate_age_threshold`
- `overdue_handlers`
- `ready_jobs`
- `oldest_handler`
- `handler_age_map`
- `age_buckets`
- `age_summary`
- `pending_age_report`
- `has_overdue_jobs`
- `assert_queue_age`

Run `python -m pytest -q tests/test_queue_age_diagnostics_20261217.py`. CI pending.
Report counts refer only to the bounded sample; bucket counts classify handlers by oldest ready job, not individual jobs.
