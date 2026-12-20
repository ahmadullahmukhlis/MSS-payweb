# Add owner-scoped filtered subscription traversal and inventory summaries

- `validate_page`
- `validate_statuses`
- `subscription_record`
- `owned_page`
- `authorized_page`
- `collect_pages`
- `status_counts`
- `inventory_report`
- `require_complete`
- `filtered_subscription_router`

Test: `python -m pytest -q tests/test_subscription_owner_inventory_20261219.py`. CI pending.

Use trusted authenticated customer mapping; pages are not a consistent database snapshot.
