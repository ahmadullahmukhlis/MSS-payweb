# Add event retry delivery workflows

Module: `pyweb.event_delivery_attempt`.

- `attempt_document(attempt)`
- `attempt_from_document(row)`
- `attempt_terminal(attempt,maximum_attempts)`
- `attempt_remaining(attempt,maximum_attempts)`
- `attempt_next(attempt,instant,*,succeeded=False,maximum_attempts=5)`
- `attempt_history(attempts,*,maximum=100)`
- `attempt_history_report(attempts)`
- `attempt_due(attempt,now,**policy)`
- `attempt_schedule(attempt,*,deadline=None,**policy)`
- `attempt_dispatch(attempt,now,dispatch,*,deadline=None,**policy)`

Regression tests provide usage examples. CI execution pending.
