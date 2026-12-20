# Add bounded state filters and zero-filled queue count reports

Existing API enhancement. 

```python
handler_counts(queue,names=['mail'],states=['pending','done'],include_zero=True)
```

## Regression contracts
1. default
2. state filter
3. zero fill
4. zero existing
5. dedupe
6. order
7. no states
8. scalar
9. infinite
10. invalid state

Run `pytest tests/test_queue_job_state_counts_by_handler.py tests/test_queue_job_state_counts_by_handler_b50.py`.
