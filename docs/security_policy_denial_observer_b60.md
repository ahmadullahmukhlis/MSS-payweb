# Isolate authorization audit failures and add bounded action validation

Observer isolation preserves a denial response but may lose an audit record. Enable only with independent monitoring of audit delivery.

Ten regression cases added.

Run `pytest tests/test_security_policy_denial_observer.py tests/test_security_policy_denial_observer_b60.py`.
