# Storage failure injection adapter

Inject into integration tests to exercise storage error handling without changing actual files. Only configured operations fail; use a disposable disk.

Run `pytest tests/test_testing_storage_failure_adapter.py`.
