# Persistent feature flag assignments

Install FeatureAssignment through an application migration. Resolve per-subject overrides from the existing Database service. Restrict writes to authorized operators. Concurrent first writes may require retry after a unique-key conflict. No rollout percentage or audit history is provided.

Run `pytest tests/test_persistent_feature_assignments.py`.
