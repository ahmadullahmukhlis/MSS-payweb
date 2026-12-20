# Add bounded ledger reconciliation classification and reports

Ten operations:
- `bounded_reconcile`
- `missing_references`
- `unexpected_references`
- `amount_mismatches`
- `currency_mismatches`
- `nonzero_differences`
- `is_reconciled`
- `require_reconciled`
- `reconciliation_summary`
- `reconciliation_report`

Run `python -m pytest -q tests/test_ledger_reconciliation_diagnostics_20261217.py`. CI pending.
