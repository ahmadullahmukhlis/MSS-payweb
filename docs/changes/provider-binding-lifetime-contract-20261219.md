# Add deployment service binding lifetime requirements and non-resolving diagnostics

- `validate_contract`
- `binding_snapshot`
- `binding_report`
- `require_binding_contract`
- `merge_binding_contracts`
- `binding_changes`
- `lifetime_counts`
- `RequiredLifetimes`
- `select_contract`
- `binding_fleet_report`

Test: `python -m pytest -q tests/test_provider_binding_lifetime_contract_20261219.py`. CI pending.

Read-only configuration checks do not instantiate factories or prove that dependencies can be resolved. Uses existing container lock.
