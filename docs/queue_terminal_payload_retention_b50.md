# Add scoped terminal payload redaction and strict confirmation checks

Existing API enhancement. The cutoff is the job available timestamp, not completion time. Use dry run before confirmed cleanup.

```python
redact(queue,before=cutoff,names=['mail'],confirmed=False)
```

## Regression contracts
1. dry run
2. confirmed
3. pending
4. cutoff
5. group
6. handler scope
7. limit
8. idempotent
9. invalid confirm
10. invalid names

Run `pytest tests/test_queue_terminal_payload_retention.py tests/test_queue_terminal_payload_retention_b50.py`.
