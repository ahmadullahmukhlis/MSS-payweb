# Add http origin port contract

API: `pyweb.http_forwarded_port`.

- `origin_parts(origin)`
- `canonical_origin(origin)`
- `same_origin(left,right)`
- `origin_with_port(origin,port)`
- `origin_with_scheme(origin,scheme)`
- `origin_inventory(origins)`
- `origin_allowed(origin,origins)`
- `origin_require(origin,origins)`
- `origin_changes(before,after)`
- `origin_port_groups(origins)`

Usage examples in regression tests. CI not verified.
