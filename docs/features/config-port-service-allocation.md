# Add config port service allocation

Module: `pyweb.config_port_values`.

- `port_union(*specs)`
- `port_spec_contains(outer,inner)`
- `port_spec_report(spec)`
- `port_service_mapping(values)`
- `port_service_conflicts(values)`
- `require_unique_service_ports(values)`
- `port_assign_services(names,spec,*,used=())`
- `port_policy_services(values,spec)`
- `port_service_changes(before,after)`
- `port_service_defaults(values,defaults,*,allowed=None)`

Regression tests provide usage examples. CI execution pending.
