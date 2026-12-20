# Add pool utilization diagnostics and safe capacity readiness checks

Utilization is measured against configured base pool size, not maximum overflow capacity; it can exceed 100%. Snapshots are not atomic.

Ten regression cases cover ordinary, failure and boundary behavior.

Run `pytest tests/test_database_pool_observability.py tests/test_database_pool_observability_b56.py`.
