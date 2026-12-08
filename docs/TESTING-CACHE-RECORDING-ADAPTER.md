# Cache operation recording adapter for tests

Inject into services using the Cache interface during tests. Records attempted operations, not guaranteed successful writes, and copies inserted values. Do not use with sensitive real cache keys or as a concurrent production telemetry system.

Run `pytest tests/test_testing_cache_recording_adapter.py`.
