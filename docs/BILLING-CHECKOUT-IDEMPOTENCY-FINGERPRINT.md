# Parameter-bound checkout idempotency keys

Integrate with StripeCheckout and an application-supplied durable atomic reservation store. Repeated identical operations reuse the same provider key; conflicting parameters are rejected. The test uses a simulated store, not distributed persistence.

Run `pytest tests/test_billing_checkout_idempotency_fingerprint.py`.
