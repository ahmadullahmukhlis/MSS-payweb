# Concurrent ASGI scoped dependency regression test

Use with disposable ASGI apps to exercise overlapping requests and inspect their responses. This helper does not start application lifespan events; manage lifespan explicitly when required.

Run `pytest tests/test_testing_asgi_request_concurrency.py`.
