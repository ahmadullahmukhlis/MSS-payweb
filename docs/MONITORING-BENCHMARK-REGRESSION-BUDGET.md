# Repeatable callable performance budget

Benchmark deterministic local operations using warmup and nearest-rank p95. Use isolated environments and tolerances; do not treat noisy shared CI measurements as production SLAs. Operations may execute repeatedly and must be safe to repeat.

Run `pytest tests/test_monitoring_benchmark_regression_budget.py`.
