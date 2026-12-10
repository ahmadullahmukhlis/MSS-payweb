# Subscription projection freshness authorization gate

Use only where a recent provider event is an explicit conservative requirement. Long-lived valid subscriptions may have no recent events and will be denied; reconcile provider state separately. This does not distinguish subscription plans or establish payment settlement.

Run `pytest tests/test_billing_subscription_freshness_gate.py`.
