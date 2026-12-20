# Add manifest allowlisted immutable asset caching with private-response exclusions

- `validate_asset_prefix`
- `validate_asset_path`
- `asset_allowlist`
- `request_eligible`
- `response_eligible`
- `immutable_header`
- `rewrite_asset_start`
- `ManifestAssetCachePolicy`
- `install_manifest_cache`
- `asset_changes`

Test: `python -m pytest -q tests/test_manifest_asset_cache_admission_20261219.py`. CI pending.

Use only trusted release manifest paths for genuinely public, content-addressed assets; replace the existing asset-cache middleware rather than stacking it. Proxies may change caching behavior.
