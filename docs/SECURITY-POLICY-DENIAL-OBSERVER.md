# Authorization denial audit callback

Use a trusted audit sink for rejected policy decisions. Audit sink failures propagate without granting access. This is not a durable audit store. Never include credentials or request bodies in the event.

Run `pytest tests/test_security_policy_denial_observer.py`.
