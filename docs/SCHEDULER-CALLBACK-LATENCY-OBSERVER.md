# Scheduler callback outcome telemetry

Wrap a synchronous Scheduler callback before registration. Observes elapsed execution time and success/failure without recording payloads or exception details. Observer errors do not change task outcomes; use a separately monitored durable metrics sink when delivery matters.

Run `pytest tests/test_scheduler_callback_latency_observer.py`.
