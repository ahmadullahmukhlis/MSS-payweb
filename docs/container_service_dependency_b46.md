# Support explicit optional service resolution without masking factory failures

Existing module enhancement; review stricter validation boundaries.

```python
resolve_service('mailer',optional=True,default=None)
```

## Regression contracts
1. required
2. missing required
3. optional missing
4. optional bound
5. factory error
6. scoped
7. scope required
8. missing container
9. unhashable
10. invalid optional

Run `python -m pytest tests/test_container_service_dependency.py tests/test_container_service_dependency_b46.py`.
