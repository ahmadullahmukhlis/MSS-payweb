# Add scheduler registration audit

API module: `pyweb.scheduler_task_registration_contract`.

- `registry_capacity(registry)`
- `registry_contains(registry,names)`
- `registry_diff(previous,current)`
- `registry_due_rate(registry)`
- `registry_interval_bounds(registry)`
- `registry_prefix(registry,prefix)`
- `registry_validate_plan(registry,entries)`
- `registry_register_plan(registry,entries)`
- `registry_require_capacity(registry,count)`
- `registry_json_report(registry)`

See regression tests for usage. CI execution pending.
