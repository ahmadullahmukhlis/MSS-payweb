# Preview multiple refund requests against one available balance

- Aggregate requested refund amounts
- Return ordered balance previews
- Allow exact available balance
- Reject batch over-allocation
- Reserve pending amounts in preview
- Exclude failed refunds
- Enforce minimum per request
- Enforce maximum per request
- Reject boolean amounts
- Bound request count

Run `python -m pytest tests/test_b67_billing_refund_request_budget.py -q`. Acceptance tests added; execution pending CI.