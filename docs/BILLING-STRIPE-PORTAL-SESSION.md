# Authenticated Stripe billing portal session service

Use the existing StripeCheckout HTTP client and credential configuration to create hosted billing portal sessions for a server-resolved customer. The return URL is trusted deployment configuration. Only standard provider domains are supported. Mock tests do not verify a live provider account.

Run `pytest tests/test_billing_stripe_portal_session.py`.
