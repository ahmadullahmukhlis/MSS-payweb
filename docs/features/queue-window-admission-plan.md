# Add queue window admission plan

Module: `pyweb.queue_execution_window`.

- `window_latest_start(window,estimate)`
- `window_dispatch_at(window,now,*,estimate=timedelta(0))`
- `window_admission(window,now,*,estimate=timedelta(0))`
- `window_limit_deadline(window,deadline)`
- `window_intersect_many(windows)`
- `window_admission_batch(windows,now,*,estimate=timedelta(0))`
- `window_ready_order(windows,now,*,estimate=timedelta(0))`
- `window_capacity_plan(windows,now,*,slots,estimate=timedelta(0))`
- `window_retry_at(window,now,delay,*,estimate=timedelta(0))`
- `window_dispatch_callback(window,now,dispatch,defer,*,estimate=timedelta(0))`

Regression tests provide usage examples. CI execution pending.
