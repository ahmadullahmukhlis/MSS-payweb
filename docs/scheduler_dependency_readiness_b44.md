# Add bounded scheduler dependency policies with optional fail-closed checks

Existing module enhancement; review stricter input validation when upgrading. Notification templates must be trusted application code.

```python
guarded_task(task,[database_ready],fail_closed=True)
```

## Regression contracts
1. ready
2. empty checks
3. skip
4. strict boolean
5. short circuit
6. skip callback
7. legacy error
8. fail closed
9. invalid callback
10. check budget

Run `python -m pytest tests/test_scheduler_dependency_readiness.py tests/test_scheduler_dependency_readiness_b44.py`.
