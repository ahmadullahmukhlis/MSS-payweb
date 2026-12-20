# Add strict bounded deployment configuration loading and schema checks

Ten implementation operations:
- `validate_budget`
- `read_config_bytes`
- `decode_config`
- `validate_keys`
- `validate_types`
- `load_checked`
- `config_digest`
- `config_changes`
- `config_report`
- `require_config_digest`

Run `python -m pytest -q tests/test_deployment_config_validation_20261219.py`. CI pending.

Use trusted configuration sources; digests are not signatures, and type checks apply at the top level. Never log configuration values.
