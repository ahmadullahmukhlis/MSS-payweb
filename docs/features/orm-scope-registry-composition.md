# Add orm scope registry composition

Module: `pyweb.orm_query_conditional_scopes`.

- `scope_registry(registry)`
- `scope_defaults(registry,requested,defaults)`
- `scope_restrict(registry,names)`
- `scope_compose(*registries)`
- `scope_chain(*scopes)`
- `scope_when(predicate,scope)`
- `scope_validate_values(registry,requested,rules)`
- `scope_query_checked(statement,registry,requested,rules)`
- `scope_authorized(statement,registry,requested,*,actor,authorize)`
- `scope_changes(before,after)`

Regression tests provide usage examples. CI execution pending.
