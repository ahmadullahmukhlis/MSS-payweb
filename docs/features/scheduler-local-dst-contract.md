# Add scheduler local dst contract

API module: `pyweb.scheduler_local_time_resolution`.

- `local_candidates(local,zone)`
- `local_time_status(local,zone)`
- `is_ambiguous(local,zone)`
- `is_nonexistent(local,zone)`
- `local_time_report(local,zone)`
- `shift_nonexistent(local,zone,*,direction=1,max_minutes=180)`
- `localize_with_policy(local,zone,*,ambiguous='earliest',nonexistent='reject')`
- `resolve_local_batch(locals_,zone,*,maximum=1000,**policy)`
- `local_day_bounds(day,zone)`
- `local_day_seconds(day,zone)`

See regression tests for usage. CI execution pending.
