# Add owner-scoped session expiration inventory and aggregate reports

- `validate_inventory`
- `inventory_clock`
- `expiry_page`
- `remaining_lifetimes`
- `expiry_buckets`
- `expiry_report`
- `require_complete_inventory`
- `authorized_inventory`
- `inventory_report`
- `expiry_inventory_router`

Test: `python -m pytest -q tests/test_session_expiry_inventory_20261219.py`. CI pending.

Only expiry aggregates are returned; no digest or CSRF value is selected. Reports may be truncated, are not global counts, and are point-in-time observations.
