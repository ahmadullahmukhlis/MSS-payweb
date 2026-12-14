# Stripe hosted checkout response validation

Wrap StripeCheckout before returning provider-hosted checkout URLs to browsers. This intentionally accepts only the standard checkout.stripe.com host; custom checkout domains need an explicit reviewed policy. It does not validate payment completion.

Run `pytest tests/test_billing_provider_checkout_url_policy.py`.
