# Application lifespan startup and shutdown regression harness

Exercise registered application lifespan contexts in isolated async tests. Does not emulate ASGI lifespan protocol messages or propagate yielded state to request scopes; use a full lifespan-aware client for those tests.

Run `pytest tests/test_testing_application_lifespan_contract.py`.
