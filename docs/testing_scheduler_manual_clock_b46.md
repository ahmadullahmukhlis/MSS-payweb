# Add thread-safe manual scheduler clocks and monotonic absolute advancement

Existing module enhancement; review stricter validation boundaries.

```python
clock=ManualClock(100); clock.advance_to(200); clock.tick(scheduler)
```

## Regression contracts
1. start
2. advance
3. advance to
4. same time
5. rewind
6. overflow
7. negative
8. bool
9. tick
10. concurrent

Run `python -m pytest tests/test_testing_scheduler_manual_clock.py tests/test_testing_scheduler_manual_clock_b46.py`.
