# Add database table dependency planning

API module: `pyweb.database_schema_table_dependency_order`.

- `dependency_levels(metadata)`
- `parallel_creation_batches(metadata)`
- `parallel_drop_batches(metadata)`
- `dependency_depth(metadata)`
- `dependency_paths(metadata,source,target,*,maximum=1000)`
- `dependency_changes(previous,current)`
- `dependency_is_valid(metadata,order)`
- `require_dependency_order(metadata,order)`
- `dependency_affected(metadata,changed)`
- `dependency_release_plan(metadata,changed)`

See tests for usage. CI verification pending.
