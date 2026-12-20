# Add checked Vite manifest dependency traversal and release asset resolution

- `validate_asset`
- `validate_graph`
- `read_graph`
- `dependency_order`
- `entry_inventory`
- `validate_prefix`
- `entry_urls`
- `require_asset_files`
- `graph_changes`
- `verified_inertia`

Test: `python -m pytest -q tests/test_inertia_manifest_dependency_graph_20261219.py`. CI pending.

Static dependency traversal tolerates cycles, dynamic imports are excluded unless selected. File existence is not integrity verification; trusted stable deployment tree required.
