# Add notification payload json contract

Module: `pyweb.notification_payload_budget`.

- `decode_notification(raw,*,maximum=65536)`
- `notification_bytes(payload,**limits)`
- `notification_digest(payload,*,maximum=65536)`
- `notification_document(payload,*,version=1,maximum=65536)`
- `notification_open_document(raw,*,version=1,maximum=65536)`
- `notification_project(payload,fields,*,maximum=65536)`
- `notification_merge(payload,updates,*,maximum=65536)`
- `notification_batch_encode(payloads,*,maximum=65536,max_total=1048576)`
- `notification_batch_decode(payloads,*,maximum=65536,max_total=1048576)`
- `notification_budget_report(payload,*,maximum=65536)`

Regression tests provide usage examples. CI execution pending.
