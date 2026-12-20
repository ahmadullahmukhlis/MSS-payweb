# Add typed tool schema complexity budgets and catalog inspection

- `validate_limits`
- `schema_metrics`
- `tool_schema_report`
- `validate_tools`
- `catalog_report`
- `require_catalog_budget`
- `select_tools`
- `schema_digest`
- `catalog_changes`
- `complexity_bounded_agent`

Test: `python -m pytest -q tests/test_agent_schema_inventory_20261219.py`. CI pending.

Structural limits count serialized schema nodes, not recursively resolved references. Existing Agent enforces full catalog size.
