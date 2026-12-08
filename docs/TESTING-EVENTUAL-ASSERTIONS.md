# Bounded eventual assertions for integration tests

Use eventually with pytest assertions for asynchronous queue, broadcasting and external-service integration tests. Retries assertion failures only, preserves the final assertion error and uses a monotonic deadline. Callbacks must be bounded and replay-safe; this does not interrupt a hanging assertion.

Run `pytest tests/test_testing_eventual_assertions.py`.
