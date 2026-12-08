# Cache operation outcome instrumentation

Wrap a compatible cache backend to record operation outcome and elapsed duration without logging keys or values. Recorder failures do not change cache results; recorder latency still contributes to request duration.

Run `pytest tests/test_distributed_cache_operation_observer.py`.
