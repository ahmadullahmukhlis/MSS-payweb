# Queue handler execution instrumentation

Wrap a synchronous registered queue handler. Metrics failures cannot change the job result. Does not record payloads or provide durable metrics delivery.

Run `pytest tests/test_queue_handler_latency_metrics.py`.
