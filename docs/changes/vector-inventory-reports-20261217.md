# Add scoped vector collection inventory summaries and reconciliation

Ten operations:
- `validate_inventory`
- `inventory_total`
- `empty_collections`
- `populated_collections`
- `inventory_summary`
- `largest_collections`
- `filter_inventory`
- `inventory_changes`
- `inventory_report`
- `require_inventory_limit`

Run `python -m pytest -q tests/test_vector_inventory_reports_20261217.py`. CI pending.
Callers must supply only authorized collection names; capacity checks are advisory, not atomic enforcement.
