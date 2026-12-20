# Add authorized pending-job schedule planning and batch rescheduling

- `validate_schedule`
- `eligible_for_schedule`
- `schedule_preview`
- `schedule_delay`
- `validate_batch`
- `preview_batch`
- `reschedule_confirmed`
- `reschedule_batch`
- `schedule_report`
- `reschedule_report`

Test: `python -m pytest -q tests/test_pending_job_reschedule_workflows_20261219.py`. CI pending.

Preview is advisory. Existing reschedule rechecks authorization and pending state; a batch can partially succeed.
