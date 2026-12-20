# Make queue lease health a single atomic aggregate with optional handler filtering

Existing API enhancement.

```python
lease_health(queue,names=['mail.deliver'],max_expired=1)
```

## Regression contracts
1. expired
2. missing
3. unhealthy
4. threshold
5. filtered
6. empty match
7. invalid clock
8. bad threshold
9. duplicate names
10. scalar

Run `pytest tests/test_queue_worker_health_probe.py tests/test_queue_worker_health_probe_b49.py`.
