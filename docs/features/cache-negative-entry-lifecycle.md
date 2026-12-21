# Add cache negative entry lifecycle

Module: `pyweb.cache_negative_entry_policy`.

- `negative_entry_json(entry)`
- `negative_entry_parse(raw)`
- `negative_entry_seconds(entry,now)`
- `negative_entry_renew(entry,now,ttl)`
- `negative_entry_cap(entry,deadline)`
- `negative_inventory(entries)`
- `negative_active_keys(entries,now)`
- `negative_expired_keys(entries,now)`
- `negative_reason_report(entries,now)`
- `negative_lookup(cache,key,now,loader,*,ttl,reason='not_found')`

Regression tests provide usage examples. CI execution pending.
