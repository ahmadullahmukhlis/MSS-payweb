# Reproducible framework latency benchmark harness

Benchmark isolated synchronous framework operations, including TestClient requests, ORM reads and cache lookups. Use disposable data, fixed workloads and report machine configuration. The harness returns latency distributions but does not simulate concurrent users or establish production throughput. No measured benchmark results are claimed by this PR.

Run `pytest tests/test_framework_latency_benchmark_harness.py`.
