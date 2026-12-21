# Add scheduler weekday window composition

API module: `pyweb.scheduler_weekday_windows`.

- `weekday_window(weekdays,start,end)`
- `window_weekdays(window)`
- `window_seconds(window)`
- `window_weekly_seconds(window)`
- `window_in_zone(window,instant,zone)`
- `any_window(windows,instant,*,zone='UTC')`
- `all_windows(windows,instant,*,zone='UTC')`
- `restrict_weekdays(window,weekdays)`
- `window_description(window)`
- `window_from_description(row)`

See regression tests for usage. CI execution pending.
