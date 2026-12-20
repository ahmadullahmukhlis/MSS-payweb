# Enforce notification envelope identity and bounded dispatch policy

Existing API enhancement; stricter validation may reject previously accepted inputs. Templates must be trusted application code.

```python
jobs.dispatch('mail','order-123',recipient,message,delay=10)
```

## Regression contracts
1. dispatch
2. deliver
3. delay
4. session
5. unknown
6. bad id
7. bool delay
8. bad registry
9. malformed payload
10. invalid delivery id

Run `pytest tests/test_notification_queue_adapter_b48.py`.
