# Add database clean session boundaries

API module: `pyweb.database_session_cleanliness_contract`.

- `is_clean(session,*,net_only=False)`
- `require_clean(session,*,net_only=False)`
- `flush_clean(session,*,net_only=False)`
- `pending_total(session,*,net_only=False)`
- `change_budget(session,*,maximum=1000,net_only=False)`
- `pending_types(session,*,net_only=False)`
- `clean_savepoint(session,*,net_only=False)`
- `clean_transaction(db,callback,*,net_only=False)`
- `flush_transaction(db,callback,*,net_only=False)`
- `cleanliness_report(session,*,net_only=False)`

See tests for usage. CI verification pending.
