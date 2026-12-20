# Extend queue latency instrumentation to context-aware handlers and safe metric clocks

Existing API enhancement; review stricter validation boundaries.

```python
instrument(handler,record,name='mail.deliver')
```

## Regression contracts
1. success
2. elapsed
3. negative clock
4. context
5. kwargs
6. handler failure
7. broken recorder
8. broken clock
9. nonfinite
10. bad name

Run `pytest tests/test_queue_handler_latency_metrics.py tests/test_queue_handler_latency_metrics_b49.py`.
