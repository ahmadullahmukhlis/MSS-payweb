# Add Horizon backlog age filtering and bounded operator summaries

Existing module enhancement; use trusted application callbacks.

```python
backlog_summary(queue,actor,['mail'],authorize,min_due_age=60)
```

## Regression contracts
1. pending total
2. due total
3. failed total
4. running total
5. waiting total
6. oldest
7. age filter
8. empty handler
9. authorization
10. invalid age

Run `python -m pytest tests/test_horizon_job_backlog_b45.py`.
