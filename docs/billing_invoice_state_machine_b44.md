# Validate invoice state transitions and revision bounds consistently

Existing module enhancement; review stricter input validation when upgrading.

```python
states.transition(invoice_id,'draft','open',0)
```

## Regression contracts
1. initial
2. missing
3. open
4. stale
5. paid terminal
6. void
7. invalid identity
8. control identity
9. revision overflow
10. invalid state type

Run `python -m pytest tests/test_billing_invoice_state_machine.py tests/test_billing_invoice_state_machine_b44.py`.
