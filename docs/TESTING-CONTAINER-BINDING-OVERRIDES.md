# Isolated container test override context

Use only in synchronous single-threaded unit tests with a disposable container. Overrides restore previous instance bindings even after exceptions. Do not wrap an asynchronous server or threaded TestClient while holding the lock.

Run `pytest tests/test_testing_container_binding_overrides.py`.
