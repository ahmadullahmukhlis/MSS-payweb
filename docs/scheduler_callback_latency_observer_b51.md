# Preserve scheduled task outcomes when instrumentation clocks fail

Existing API enhancement.

## Regression contracts
1. result
2. duration
3. negative
4. args
5. kwargs
6. clock failure
7. invalid clock
8. recorder failure
9. callback error
10. invalid name

Run `pytest tests/test_scheduler_callback_latency_observer.py tests/test_scheduler_callback_latency_observer_b51.py`.
