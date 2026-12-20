# Add aggregate tax budgets and propagate total limits

- Accept inclusive tax budget
- Reject aggregate tax overage
- Support zero tax budget
- Reject boolean budget
- Reject negative budget
- Bound tax budget
- Reject fractional budget
- Aggregate multiple lines
- Reject excessive net before provider
- Accept exact total and tax ceilings

Run `python -m pytest tests/test_b66_billing_tax_quote_ceiling.py -q`. New limits are optional. Review compatibility before deployment.
