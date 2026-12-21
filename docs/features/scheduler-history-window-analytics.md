# Add scheduler history window analytics

Module: `pyweb.scheduler_execution_history`.

- `history_window(history,name,*,start,end,limit=200,state=None)`
- `history_window_counts(history,name,**options)`
- `history_window_durations(history,name,**options)`
- `history_window_success_ratio(history,name,**options)`
- `history_window_report(history,name,**options)`
- `history_window_slow_runs(history,name,*,minimum_seconds,**options)`
- `history_window_failure_ids(history,name,**options)`
- `history_window_running_ids(history,name,**options)`
- `history_window_last(history,name,**options)`
- `history_window_require_success(history,name,*,minimum_ratio=1.0,**options)`

Window queries use inclusive start and exclusive end. Test doubles cover report behavior; database integration requires CI.
CI execution pending.
