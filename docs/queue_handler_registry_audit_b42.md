# Add paginated unregistered-job audit reports with state filters

Updates existing framework functionality. New optional parameters preserve the default calling convention.

```python
audit_page(queue,limit=20,states=['pending'])
```

## Regression contracts
1. legacy api
2. active only
3. registered excluded
4. page limit
5. next cursor
6. resume
7. state filter
8. empty page
9. invalid state
10. invalid limit

Run `python -m pytest tests/test_queue_handler_registry_audit.py tests/test_queue_handler_registry_audit_b42.py`.
