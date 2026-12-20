# Add read-only invoice credit balance and transaction chain validation

- `validate_currency`
- `validate_amount`
- `balance_record`
- `opening_balance`
- `validate_chain`
- `chain_totals`
- `balance_matches`
- `require_balance_match`
- `type_totals`
- `reconciliation_report`

Test: `python -m pytest -q tests/test_invoice_credit_balance_reconciliation_20261219.py`. CI pending.

Supply complete chronological, same-currency transactions in provider order. Negative means invoice credit, not a cash wallet. No balance mutation.
