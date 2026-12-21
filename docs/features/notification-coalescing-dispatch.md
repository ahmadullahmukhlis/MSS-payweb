# Add notification coalescing dispatch

API: `pyweb.notification_coalescing_plan`.

- `coalescing_inventory(records,*,maximum=10000)`
- `coalescing_counts(records,**options)`
- `coalescing_savings(records,**options)`
- `coalesced_payloads(records,**options)`
- `coalesced_merge(records,merge,*,key_fields=('recipient','topic'),maximum=10000)`
- `coalesced_chunk_plan(records,*,batch_size=50,**options)`
- `coalesced_report(records,**options)`
- `coalesced_select(records,keys,**options)`
- `coalesced_require_limit(records,limit,**options)`
- `coalesced_dispatch(records,send,*,authorize,**options)`

Usage examples in regression tests. CI not verified.
