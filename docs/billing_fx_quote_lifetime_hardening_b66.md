# Add FX quote freshness and converted amount limits

- Accept exact freshness boundary
- Reject stale quotes
- Support zero-age policy
- Accept exact converted cap
- Reject converted overage
- Apply cap to negative amounts
- Support zero conversion budget
- Reject boolean age cap
- Reject negative age cap
- Reject fractional target cap

Run `python -m pytest tests/test_b66_billing_fx_quote_lifetime.py -q`. New limits are optional. Review compatibility before deployment.
