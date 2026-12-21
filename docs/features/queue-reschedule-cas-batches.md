# Add queue reschedule cas batches

Module: `pyweb.queue_pending_reschedule`.

- `schedule_change(job_id,expected_available,available)`
- `schedule_change_plan(items)`
- `schedule_plan_summary(items)`
- `schedule_plan_delta(items)`
- `schedule_plan_targets(items)`
- `schedule_plan_expected(items)`
- `schedule_plan_reverse(items)`
- `schedule_plan_changed(items)`
- `schedule_plan_apply(queue,items,*,actor,authorize,confirmed)`
- `schedule_plan_report(queue,items,**options)`

CAS applies per job, not atomically across the batch.
Regression tests provide usage examples. CI execution pending.
