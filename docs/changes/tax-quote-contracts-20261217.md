# Add tax quote arithmetic validation and line reconciliation

Ten operations:
- `validate_quote`
- `line_totals`
- `effective_tax_rate`
- `tax_free_lines`
- `taxed_lines`
- `tax_difference`
- `line_tax_difference`
- `require_tax_budget`
- `tax_report`
- `quote_checked_tax`

Run `python -m pytest -q tests/test_tax_quote_contracts_20261217.py`. CI pending.
Arithmetic checks do not establish tax-law compliance or authenticate a provider quote. Compare only equivalent jurisdiction and line scope.
