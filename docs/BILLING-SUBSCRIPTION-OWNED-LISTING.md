# Authenticated subscription inventory endpoint

Mount with an authenticated customer resolver. Lists only local subscription projections belonging to that customer, ordered by ID. Webhook lag may make local statuses stale; reconcile with the provider before granting critical entitlements.

Run `pytest tests/test_billing_subscription_owned_listing.py`.
