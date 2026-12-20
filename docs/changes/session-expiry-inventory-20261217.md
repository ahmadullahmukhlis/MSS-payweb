# Add authorized session expiry inventory and bounded diagnostics

Ten operations:
- `validate_user_id`
- `authorize_inventory`
- `session_expiries`
- `sample_remaining_lifetimes`
- `expiry_bounds`
- `expiring_count`
- `expiry_sample_report`
- `authorized_session_report`
- `require_complete_expiry_sample`
- `require_session_capacity`

Run `python -m pytest -q tests/test_session_expiry_inventory_20261217.py`. CI pending.

Authorized inventory exposes expiry timestamps only, never token or CSRF digests. Capacity checks are snapshots, not atomic admission.
