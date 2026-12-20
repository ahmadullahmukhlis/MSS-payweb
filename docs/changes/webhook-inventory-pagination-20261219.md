# Add authorized webhook event traversal and bounded inventory diagnostics

- `validate_page_options`
- `validate_page`
- `authorized_page`
- `iter_event_pages`
- `collect_events`
- `event_kind_counts`
- `event_ids`
- `inventory_report`
- `require_complete_inventory`
- `authorized_inventory_report`

Run `python -m pytest -q tests/test_webhook_inventory_pagination_20261219.py`. CI pending.

Operator-only inventory, reauthorized per page. Results are not a consistent snapshot; complete means no next cursor from the selected starting point.
