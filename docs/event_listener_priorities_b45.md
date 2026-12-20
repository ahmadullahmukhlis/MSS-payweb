# Add bounded priority event registration and explicit listener inspection

Existing module enhancement; review stricter validation boundaries when upgrading.

```python
events=PriorityEvents(maximum=100); events.inventory('order.created')
```

## Regression contracts
1. order
2. inventory
3. once removed
4. event isolation
5. budget
6. capacity reused
7. bool token
8. priority cap
9. name cap
10. invalid budget

Run `python -m pytest tests/test_event_listener_priorities.py tests/test_event_listener_priorities_b45.py`.
