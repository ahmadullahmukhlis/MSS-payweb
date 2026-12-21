# Add config network admission contract

Module: `pyweb.config_ip_networks`.

- `network_version_groups(values)`
- `network_match(address,values)`
- `network_require_match(address,values)`
- `network_batch_addresses(addresses,values,*,maximum=1000)`
- `network_policy_report(address,*,allowed,denied=())`
- `network_is_subset(requested,allowed)`
- `network_restrict(requested,allowed)`
- `network_policy_changes(before,after)`
- `network_subnets(value,prefix,*,maximum=1024)`
- `network_policy_callback(allowed,*,denied=())`

Regression tests provide usage examples. CI execution pending.
