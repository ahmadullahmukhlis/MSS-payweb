# Add referential action inventory and cascade review

Ten operations:
- `normalize_action`
- `action_inventory`
- `keys_with_action`
- `delete_cascades`
- `nullifying_keys`
- `action_mismatches`
- `action_changes`
- `action_summary`
- `action_report`
- `require_no_delete_cascades`

Run `python -m pytest -q tests/test_foreign_key_action_inventory_20261217.py`. CI pending.
