# Validate queued mail envelopes at submission and delivery

Existing API enhancement; stricter validation may reject previously accepted inputs. Templates must be trusted application code.

```python
mail.send(sender,recipient,subject,body,delay=60)
```

## Regression contracts
1. dispatch
2. delivery
3. session
4. delay
5. invalid delay
6. invalid address
7. header control
8. body budget
9. missing field
10. invalid delivery

Run `pytest tests/test_mail_transactional_queue_b48.py`.
