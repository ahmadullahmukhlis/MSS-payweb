# Add bounded priority listener registration and inspection workflows

- `validate_registration`
- `register_checked`
- `listener_inventory`
- `event_names`
- `listener_counts`
- `register_batch`
- `remove_batch`
- `remove_event`
- `dispatch_checked`
- `registry_report`

Test: `python -m pytest -q tests/test_priority_listener_registration_20261219.py`. CI pending.

Uses the existing in-process registry and RLock. Dispatch callbacks execute outside the lock; existing once-listener and exception semantics remain unchanged.
