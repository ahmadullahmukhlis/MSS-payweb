# Add configurable invoice aging account summaries

- Aggregate balances by account
- Separate accounts
- Separate currencies
- Preserve aging buckets
- Return global balances
- Omit fully paid invoices
- Handle empty input
- Reject cross-account duplicate invoice IDs
- Validate account identifiers
- Enforce invoice inventory budget

Run `python -m pytest tests/test_b67_billing_invoice_aging_report.py -q`. Acceptance tests added; execution pending CI.