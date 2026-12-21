# Add worker heartbeat fleet

Module: `pyweb.queue_worker_heartbeat_state`.

- `heartbeat_document(heartbeat)`
- `heartbeat_from_document(row)`
- `heartbeat_remaining(heartbeat,now)`
- `heartbeat_inventory(heartbeats)`
- `heartbeat_fleet_status(heartbeats,now)`
- `heartbeat_expired(heartbeats,now)`
- `heartbeat_next_expiration(heartbeats,now)`
- `heartbeat_merge(previous,current)`
- `heartbeat_require_alive(heartbeats,now,required)`
- `heartbeat_fleet_report(heartbeats,now)`

Regression tests provide usage examples. CI execution pending.
