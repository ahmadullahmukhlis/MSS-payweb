# Bound policy composition and add opt-in fail-closed exception handling

Fail-closed mode stops at an encountered exception; existing short-circuit semantics are retained. Policies must be synchronous.

Ten regression cases added.

Run `pytest tests/test_security_authorization_policy_composition.py tests/test_security_authorization_policy_composition_b60.py`.
