# Add installed console entrypoint inventory and release policies

Ten implementation operations:
- `entrypoint_inventory`
- `validate_expected`
- `entrypoint_names`
- `entrypoint_target`
- `entrypoint_diff`
- `missing_entrypoints`
- `entrypoint_report`
- `require_exact_entrypoints`
- `entrypoint_digest`
- `require_entrypoint_digest`

Run `python -m pytest -q tests/test_release_entrypoint_inventory_20261219.py`. CI pending.

Metadata checks do not import or execute installed commands. Hashes are not signatures.
