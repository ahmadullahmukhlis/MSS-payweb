# Application production configuration validation

Register ProductionSettingsProvider in Application providers to fail startup for selected unsafe production settings. This intentionally requires a non-SQLite database and explicit HTTPS CORS origins in production. It does not verify database connectivity, secret strength or TLS termination.

Run `pytest tests/test_config_runtime_validation.py`.
