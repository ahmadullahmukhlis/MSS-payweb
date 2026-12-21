# Add authorization denial audit workflows

Module: `pyweb.security_policy_denial_observer`.

- `denial_event(user_id,action)`
- `denial_event_validate(row)`
- `denial_event_record(record,user_id,action,*,isolate=False)`
- `denial_inventory(events,*,maximum=1000)`
- `denial_action_counts(events)`
- `denial_user_counts(events)`
- `denial_public_report(events)`
- `denial_record_chain(*recorders,*,isolate=False)`
- `denial_filter_actions(record,actions)`
- `audited_policy_dependency(auth,policy,record,*,action,isolate_observer=False)`

Regression tests provide usage examples. CI execution pending.
