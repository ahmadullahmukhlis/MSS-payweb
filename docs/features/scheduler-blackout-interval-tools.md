# Add scheduler blackout interval tools

API module: `pyweb.scheduler_blackout_policy`.

- `normalize_blackouts(intervals,*,maximum=128)`
- `blackout_at(instant,intervals)`
- `blackout_duration(intervals)`
- `next_blackout(instant,intervals)`
- `blackout_release(instant,intervals)`
- `clip_blackouts(intervals,start,end)`
- `available_intervals(start,end,intervals)`
- `available_duration(start,end,intervals)`
- `blackout_report(start,end,intervals)`
- `filter_blackout_instants(instants,intervals,*,maximum=1000)`

See regression tests for usage. CI execution pending.
