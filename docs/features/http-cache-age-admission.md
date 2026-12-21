# Add http cache age admission

Module: `pyweb.http_cache_age`.

- `freshness_deadline(date,max_age)`
- `age_header_value(date,now,age=0)`
- `age_response(response,date,now,age=0)`
- `age_from_response(response,*,now)`
- `freshness_state(max_age,age,*,stale_while_revalidate=0)`
- `cache_age_decision(max_age,age,*,stale_while_revalidate=0)`
- `cache_age_inventory(entries,*,now)`
- `cache_age_expired(entries,*,now)`
- `cache_age_report(entries,*,now)`
- `cache_age_revalidate(response,*,now,max_age,stale_while_revalidate=0)`

Regression tests provide usage examples. CI execution pending. Inbound correlation IDs should only be trusted behind a trusted proxy.
