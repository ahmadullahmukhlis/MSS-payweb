# Subscription out-of-order webhook integration tests

Verify that delayed and equal-timestamp subscription events do not overwrite the newer local projection. Equal timestamps remain ambiguous and need provider reconciliation. Uses synthetic webhook events and a local database only.

Run `pytest tests/test_billing_subscription_event_order_regression.py`.
