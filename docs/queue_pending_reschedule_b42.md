# Add compare-and-swap queue rescheduling with explicit original-time preconditions

Updates existing framework functionality. New optional parameters preserve the default calling convention.

```python
reschedule(queue,1,20,actor=actor,authorize=authorize,expected_available=10)
```

## Regression contracts
1. matching precondition
2. stale precondition
3. optional precondition
4. denied
5. truthy denied
6. missing
7. running
8. grouped
9. invalid timestamp
10. invalid precondition

Run `python -m pytest tests/test_queue_pending_reschedule.py tests/test_queue_pending_reschedule_b42.py`.
