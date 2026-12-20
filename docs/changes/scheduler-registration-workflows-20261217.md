# Add scheduler task registration planning and inventory checks

Ten operations:
- `task_names`
- `has_task`
- `interval`
- `missing_tasks`
- `tasks_with_interval`
- `interval_groups`
- `validate_batch`
- `register_batch`
- `interval_mismatches`
- `registration_report`

Run `python -m pytest -q tests/test_scheduler_registration_workflows_20261217.py`. CI pending.
Batch validation precedes registration; scheduler exceptions can cause partial registration.
