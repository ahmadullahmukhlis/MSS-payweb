# Add config deployment drift gates

Module: `pyweb.config_public_drift_report`.

- `drift_document(drift)`
- `drift_from_document(row)`
- `drift_require_ready(drift)`
- `drift_json(drift)`
- `drift_fleet(expected,deployments,**options)`
- `drift_fleet_report(expected,deployments,**options)`
- `drift_fleet_gate(expected,deployments,**options)`
- `drift_field_counts(expected,deployments,**options)`
- `drift_public_gate(expected,actual,**options)`
- `drift_health_check(expected,load,**options)`

Regression tests provide usage examples. CI execution pending.
