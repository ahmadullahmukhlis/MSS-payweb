# Add authorization scope contract

API module: `pyweb.security_authorization_scope_boundary`.

- `scope_inventory(values)`
- `missing_scopes(actual,required)`
- `has_all_scopes(actual,required)`
- `has_any_scope(actual,required)`
- `scope_intersection(left,right)`
- `scope_changes(previous,current)`
- `restrict_scopes(actual,allowed)`
- `require_scope_subset(requested,allowed)`
- `scope_decision(actual,required,*,match='all')`
- `require_any_scope(auth,load_scopes,*required)`

See regression tests for usage. CI execution pending.
