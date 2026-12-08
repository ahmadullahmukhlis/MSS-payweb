# Database-backed circuit breaker

Install CircuitState via migration. Use permits before external requests and failure on classified transient errors. Reset explicitly after recovery. This is a shared cooldown gate, not exclusive half-open probing; row locks require a compatible database. Concurrent SQLite behavior is not guaranteed.

Run `pytest tests/test_shared_circuit_breaker.py`.
