# Subscription event ordering policy

Use with trusted, monotonically versioned subscription snapshots and persist updates atomically with entitlement changes. Provider event timestamps are not necessarily monotonic revisions; fetch authoritative snapshots when the provider does not expose revisions. This is a state ordering policy, not a full billing synchronizer.

Run `pytest tests/test_billing_subscription_event_policy.py`.
