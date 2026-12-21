# Add notification expiry admission

Module: `pyweb.notification_expiration_policy`.

- `expiry_delivery_at(expiry,now,*,estimate=timedelta(0))`
- `expiry_retry_at(expiry,now,delay,*,estimate=timedelta(0))`
- `expiry_batch_states(expiries,now)`
- `expiry_batch_active(expiries,now,*,estimate=timedelta(0))`
- `expiry_batch_purge(expiries,now)`
- `expiry_delivery_order(expiries,now,*,estimate=timedelta(0))`
- `expiry_earliest_deadline(expiries,now)`
- `expiry_limit_batch(expiries,deadline)`
- `expiry_delivery_report(expiries,now)`
- `expiry_dispatch(expiry,now,send,defer,*,estimate=timedelta(0))`

Regression tests provide usage examples. CI execution pending.
