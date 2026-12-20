# Add locale catalog parity, safe fallback and versioned public delivery

- `validate_locale`
- `validate_catalog`
- `catalog_inventory`
- `catalog_gaps`
- `require_catalog_parity`
- `resolve_catalog`
- `catalog_digest`
- `catalog_changes`
- `versioned_catalog_router`
- `release_report`

Test: `python -m pytest -q tests/test_localized_catalog_release_contract_20261219.py`. CI pending.

Public translation strings only. Locale keys are canonical subset of BCP 47. Conditional GET recognizes exact strong ETag; no wildcard/list matching.
