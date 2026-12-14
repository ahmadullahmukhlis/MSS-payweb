# Owned subscription cancellation endpoint

Mount with a trusted customer resolver and cancellation policy. The existing Stripe service schedules cancellation at period end. Do not infer immediate termination from the response; await reconciliation. Customer mapping must be immutable for the lifetime of an operation.

Run `pytest tests/test_billing_subscription_cancellation_policy.py`.
