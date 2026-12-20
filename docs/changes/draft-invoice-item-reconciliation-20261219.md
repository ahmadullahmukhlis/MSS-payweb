# Add draft invoice item amount and currency reconciliation utilities

- `validate_currency`
- `validate_item`
- `validate_items`
- `item_totals`
- `require_item_total`
- `item_changes`
- `invoice_item_report`
- `require_item_budget`
- `item_amounts`
- `reconcile_draft_items`

Test: `python -m pytest -q tests/test_draft_invoice_item_reconciliation_20261219.py`. CI pending.

Read-only item reconciliation; expected amount is an item subtotal, not final invoice total after tax, discounts or credits. Supply complete owner-authorized rows.
