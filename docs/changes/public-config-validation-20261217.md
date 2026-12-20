# Add typed public frontend configuration contracts and version reporting

Ten operations:
- `public_names`
- `missing_public_names`
- `public_values`
- `public_defaults`
- `typed_public_values`
- `public_config_digest`
- `public_config_etag`
- `public_config_size`
- `public_config_changes`
- `public_config_response`

Run `python -m pytest -q tests/test_public_config_validation_20261217.py`. CI pending.
Only allowlist values intentionally suitable for public disclosure. Prefixes alone cannot detect secrets.
