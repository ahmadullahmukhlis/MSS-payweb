# Add production debug flag parsing and deployment consistency checks

- `parse_debug_flag`
- `environment_debug`
- `debug_snapshot`
- `debug_conflicts`
- `production_report`
- `require_production`
- `debug_changes`
- `require_matching_flags`
- `ExplicitProductionDebugGuard`
- `fleet_debug_report`

Test: `python -m pytest -q tests/test_production_debug_configuration_audit_20261219.py`. CI pending.

Opt-in startup provider; explicitly pass trusted process environment. This does not detect debug exposure in external middleware.
