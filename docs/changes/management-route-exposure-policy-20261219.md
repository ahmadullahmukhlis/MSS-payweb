# Add nested management route inventory and deployment exposure gates

- `validate_management_paths`
- `mounted_routes`
- `management_matches`
- `validate_allowed`
- `management_report`
- `require_management_policy`
- `opaque_mounts`
- `require_auditable_mounts`
- `exposure_changes`
- `ManagementExposureGuard`

Test: `python -m pytest -q tests/test_management_route_exposure_policy_20261219.py`. CI pending.

Registration audit, not proof of network reachability or authorization. Opaque mounts require manual inspection. Register the guard after all routes.
