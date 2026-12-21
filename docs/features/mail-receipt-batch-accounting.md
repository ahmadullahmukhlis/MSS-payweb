# Add mail receipt batch accounting

Module: `pyweb.mail_delivery_receipt`.

- `receipt_inventory(receipts,*,max_items=1000)`
- `receipt_outcomes(receipts,**limits)`
- `receipt_totals(receipts,**limits)`
- `receipt_acceptance_ratio(receipts,**limits)`
- `receipt_group_by_message(receipts,**limits)`
- `receipt_merge_retries(receipts,**limits)`
- `receipt_retry_plan(receipts,**limits)`
- `receipt_public_report(receipts,**limits)`
- `receipt_incomplete_ids(receipts,**limits)`
- `require_receipt_batch_complete(receipts,**limits)`

Reports count SMTP acceptance, not inbox delivery.
Regression tests provide usage examples. CI execution pending.
