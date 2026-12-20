# Add strict Stripe checkout response and redirect policy contracts

- `validate_session_id`
- `checkout_origin`
- `strict_checkout`
- `checkout_report`
- `require_checkout_identity`
- `checkout_redirect`
- `checkout_json`
- `StrictCheckout`
- `validate_many`
- `checkout_origin_report`

Run `python -m pytest -q tests/test_checkout_url_validation_20261219.py`. CI pending.

Only Stripe hosted checkout origin is supported. URLs may contain confidential session details; never log them. Origin checks do not establish payment success.
