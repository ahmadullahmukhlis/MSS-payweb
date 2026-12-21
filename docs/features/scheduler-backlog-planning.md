# Add scheduler backlog planning

API module: `pyweb.scheduler_missed_run_policy`.

- `backlog_count(first,now,interval)`
- `latest_due(first,now,interval)`
- `next_due(first,now,interval)`
- `backlog_plan(first,now,interval,*,limit=100,policy='all')`
- `backlog_cursor(first,now,interval,*,limit=100)`
- `backlog_age(first,now,interval)`
- `recent_due(first,now,interval,*,limit=100)`
- `due_within(first,now,interval,window,*,limit=100)`
- `backlog_batches(first,now,interval,*,batch_size=10,limit=100)`
- `backlog_is_overdue(first,now,interval,threshold)`

See regression tests for usage. CI execution pending.
