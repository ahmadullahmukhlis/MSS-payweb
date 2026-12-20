# Verify multiple checkout price expectations before checkout

- Preserve requested order
- Support plan generators
- Reject duplicate plans
- Reject empty plans
- Reject bare strings
- Limit plan count
- Preflight missing expectations
- Preflight malformed expectations
- Reject amount mismatches
- Reject interval mismatches

Run `python -m pytest tests/test_b67_billing_provider_price_expectations.py -q`. Acceptance tests added; execution pending CI.