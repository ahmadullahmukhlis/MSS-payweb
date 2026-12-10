# Authenticated customer checkout endpoint

Mount with a server-controlled customer resolver and explicit plan entitlement policy. Idempotency keys are namespaced by authenticated principal; a reused request ID with different parameters should be rejected by Stripe. Rate limits and provider error mapping require deployment configuration.

Run `pytest tests/test_billing_checkout_owned_customer_route.py`.
