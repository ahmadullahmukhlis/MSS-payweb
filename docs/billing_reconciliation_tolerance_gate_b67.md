# Enforce cumulative absolute ledger discrepancy budgets

- Preserve exact matches
- Accept inclusive discrepancy budget
- Detect offsetting discrepancies
- Report absolute discrepancies
- List exceeded currencies
- Preserve missing-record rejection
- Isolate currencies
- Reject boolean budgets
- Require all configured currency budgets
- Bound input inventory

Run `python -m pytest tests/test_b67_billing_reconciliation_tolerance_gate.py -q`. Acceptance tests added; execution pending CI.