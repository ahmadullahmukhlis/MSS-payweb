# Typed agent application service provider

Register a typed read-only Agent in the application service container. The trusted tool authorization callbacks must inspect per-run context. Do not mutate the registered tool catalog after startup; provider thread safety must be established before concurrent use.

Run `pytest tests/test_ai_agent_service_provider.py`.
