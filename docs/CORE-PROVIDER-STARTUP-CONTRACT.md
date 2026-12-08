# Startup service binding contract checks

Validate required singleton or instance service contracts during Application boot. Factories may be resolved eagerly. Scoped services cannot be checked outside an active scope; do not use this provider for them.

Run `pytest tests/test_core_provider_startup_contract.py`.
