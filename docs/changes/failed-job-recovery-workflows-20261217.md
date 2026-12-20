# Add bounded failed-job recovery planning and result reconciliation

Ten operations:
- `validate_identities`
- `preview`
- `plan_pages`
- `select_pending_retries`
- `apply_checked`
- `successful_ids`
- `unrecovered_ids`
- `result_report`
- `apply_report`
- `require_recovered`

Run `python -m pytest -q tests/test_failed_job_recovery_workflows_20261217.py`. CI pending.
Operator authorization is the caller's responsibility. Preview is not a reservation; concurrent workers can change state. Retry must be safe for the job's side effects.
