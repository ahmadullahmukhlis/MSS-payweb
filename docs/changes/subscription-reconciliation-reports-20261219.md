# Add authorized bounded subscription reconciliation and discrepancy reports

- `validate_subscription`
- `validate_selection`
- `validate_customer`
- `validate_result`
- `inspect_authorized`
- `inspect_batch`
- `mismatches`
- `reconciliation_report`
- `require_consistent`
- `reconcile_report`

Test: `python -m pytest -q tests/test_subscription_reconciliation_reports_20261219.py`. CI pending.

Read-only provider inspection; use trusted customer authorization. Sequential provider calls, not a point-in-time snapshot.
