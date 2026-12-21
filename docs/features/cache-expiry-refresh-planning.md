# Add cache expiry refresh planning

Module: `pyweb.cache_expiry_window`.

- `expiry_from_deadlines(created,fresh_until,expires_at)`
- `expiry_age(window,now)`
- `expiry_refresh_at(window,*,lead=timedelta(0))`
- `expiry_refresh_due(window,now,*,lead=timedelta(0))`
- `expiry_ttl_seconds(window,now)`
- `expiry_extend_stale(window,delta)`
- `expiry_cap(window,deadline)`
- `expiry_inventory(windows,now)`
- `expiry_refresh_candidates(windows,now,*,lead=timedelta(0))`
- `expiry_read_or_refresh(window,now,value,refresh,*,allow_stale=True)`

Regression tests provide usage examples. CI execution pending.
