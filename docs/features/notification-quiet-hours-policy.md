# Add notification quiet hours policy

API: `pyweb.notification_quiet_hours`.

- `quiet_hours_document(policy)`
- `quiet_hours_from_document(row)`
- `quiet_duration(policy)`
- `quiet_hours_delay(policy,instant)`
- `quiet_delivery_deadline(policy,instant,deadline)`
- `quiet_delivery_plan(policy,instant,*,deadline=None)`
- `quiet_hours_batch(policy,instants,*,maximum=1000)`
- `quiet_hours_with_zone(policy,zone)`
- `quiet_hours_filter(policy,instants,*,quiet=True,maximum=1000)`
- `deliver_outside_quiet_hours(policy,instant,send,*,defer,deadline=None)`

Usage examples in regression tests. CI not verified.
