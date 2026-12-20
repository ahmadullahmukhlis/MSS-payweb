# Add SHA-384 SRI verification, bounded inventory and asset tag generation

- `validate_asset_names`
- `validate_sri`
- `bounded_manifest`
- `validate_manifest`
- `verify_assets`
- `require_integrity`
- `integrity_changes`
- `manifest_json`
- `asset_tag`
- `release_tags`

Test: `python -m pytest -q tests/test_sri_release_validation_20261219.py`. CI pending.

Use a stable trusted build directory; not resistant to concurrent file replacement. Hashes do not authenticate manifest. Tags are limited to JS and CSS.
