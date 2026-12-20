# Add pagination payload navigation and consistency contracts

Ten implementation operations:
- `validate_payload`
- `page_offset`
- `item_bounds`
- `previous_page`
- `next_page`
- `page_window`
- `navigation_payload`
- `map_items`
- `require_full_page`
- `page_report`

Run `python -m pytest -q tests/test_inertia_pagination_navigation_20261217.py`. CI pending.

Totals must come from the caller; navigation does not guarantee consistent database snapshots.
