# Add event schema migration delivery

Module: `pyweb.event_schema_versions`.

- `event_version_plan(registry,name,source,target)`
- `event_version_require(registry,name,source,target)`
- `event_version_document(name,version,payload)`
- `upgrade_event_document(registry,document,target)`
- `upgrade_event_batch(registry,documents,targets,*,maximum=100)`
- `upgrade_event_latest(registry,document)`
- `event_migration_handler(registry,name,target,handler)`
- `event_migration_catalog_diff(before,after)`
- `event_migration_copy(registry)`
- `event_migration_compose(*registries)`

Regression tests provide usage examples. CI execution pending.
