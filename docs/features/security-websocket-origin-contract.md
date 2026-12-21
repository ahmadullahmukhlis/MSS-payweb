# Add security websocket origin contract

API module: `pyweb.security_websocket_origin_guard`.

- `canonical_origin(value)`
- `origin_inventory(values)`
- `origin_allowed(value,origins)`
- `origin_header_values(headers)`
- `websocket_origin_decision(headers,origins)`
- `require_websocket_origin(headers,origins)`
- `restricted_origins(origins,requested)`
- `origin_changes(before,after)`
- `guarded_websocket(app,origins)`
- `install_websocket_origin_guard(app,origins)`

See regression tests for usage. CI execution pending.
