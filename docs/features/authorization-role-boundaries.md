# Add authorization role boundaries

API module: `pyweb.security_route_role_dependency`.

- `role_inventory(roles)`
- `has_roles(actual,required,*,match='all')`
- `role_difference(actual,required)`
- `role_changes(previous,current)`
- `restrict_roles(actual,allowed)`
- `role_decision(actual,required,*,match='all')`
- `require_all_roles(auth,load_roles,*roles)`
- `role_policy(required,*,match='all')`
- `role_subset(requested,allowed)`
- `role_assignment_report(actual,requested,allowed)`

See regression tests for usage. CI execution pending.
