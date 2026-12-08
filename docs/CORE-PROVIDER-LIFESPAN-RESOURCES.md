# Application lifespan resource management

Pass managed_lifespan to Application to initialize trusted asynchronous resource context managers in order and release them in reverse order, including partial startup failures. Each resource owns cleanup of its container binding.

Run `pytest tests/test_core_provider_lifespan_resources.py`.
