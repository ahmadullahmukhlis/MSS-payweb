# Add exact currency quote inspection and reconciliation

Ten operations:
- `validate_rate`
- `exact_target_minor`
- `rounding_residual`
- `conversion_quote`
- `verify_quote`
- `convert_batch`
- `batch_conversion_report`
- `compare_quotes`
- `require_target`
- `quote_difference`

Run `python -m pytest -q tests/test_currency_quote_reconciliation_20261217.py`. CI pending.
Quotes do not authenticate rates or identify currencies; compare only quotes for the same currency pair. Rounding differences are not fees.
