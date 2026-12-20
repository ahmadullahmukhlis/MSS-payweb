# Add schema dependency graph inspection and migration ordering

Ten operations:
- `dependency_edges`
- `direct_parents`
- `direct_children`
- `root_tables`
- `leaf_tables`
- `ancestor_tables`
- `descendant_tables`
- `drop_order`
- `selected_order`
- `dependency_report`

Run `python -m pytest -q tests/test_schema_dependency_inventory_20261217.py`. CI pending.
Deferred and self-referencing constraints are excluded from dependency ordering; migrations must manage those constraints explicitly.
