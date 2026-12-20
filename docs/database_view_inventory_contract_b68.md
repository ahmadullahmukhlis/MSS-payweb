# Add bounded database view inventory and exact-match policy

- Preserve subset checks
- Verify exact view inventory
- Reject unexpected views
- Detect missing views
- Reject scalar names
- Reject noniterable names
- Reject blank names
- Limit requested inventory
- Validate exact flag
- Validate schema

Run `python -m pytest tests/test_b68_database_view_inventory_contract.py -q`. Acceptance tests added; execution pending CI. Stricter contracts reject malformed inputs.