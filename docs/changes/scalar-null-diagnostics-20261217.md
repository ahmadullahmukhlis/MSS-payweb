# Add explicit scalar null and missing-row query contracts

Ten operations:
- `scalar_state`
- `scalar_exists`
- `scalar_default_missing`
- `scalar_default_null`
- `require_scalar`
- `require_nonnull_scalar`
- `scalar_matches`
- `scalar_is_null`
- `scalar_report`
- `map_scalar`

Run `python -m pytest -q tests/test_scalar_null_diagnostics_20261217.py`. CI pending.
