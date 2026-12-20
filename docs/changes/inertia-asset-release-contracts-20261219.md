# Add validated Inertia asset release inventories and version comparisons

Ten implementation operations:
- `validate_manifest`
- `asset_path`
- `asset_version`
- `entry_names`
- `entry_assets`
- `asset_inventory`
- `release_changes`
- `release_report`
- `require_version`
- `checked_inertia`

Run `python -m pytest -q tests/test_inertia_asset_release_contracts_20261219.py`. CI pending.

Manifest version is a content hash, not a signature. Only use trusted release manifests. Inventory includes direct entry files and stylesheets, not all dependency graph assets.
