# Add strict schema mode and explicit serialized payload revalidation

Existing API enhancement; review stricter validation when upgrading.

```python
JobContract(queue,'mail.send',Payload,handler,strict=True)
```

## Regression contracts
1. dispatch
2. coercion
3. strict
4. schema default
5. handler
6. context
7. delay session
8. invalid delay
9. invalid name
10. invalid strict

Run `pytest tests/test_queue_payload_contracts_b48.py`.
