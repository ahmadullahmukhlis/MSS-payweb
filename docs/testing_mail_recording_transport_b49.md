# Add exact mail envelope assertions and immutable recording snapshots

Existing API enhancement for test environments.

```python
mailer.assert_sent(recipient,subject='Receipt',sender=sender,count=1)
```

## Regression contracts
1. snapshot
2. sender
3. body
4. subject
5. wrong sender
6. zero count
7. sequence
8. wrong sequence
9. invalid count
10. reset

Run `pytest tests/test_testing_mail_recording_transport.py tests/test_testing_mail_recording_transport_b49.py`.
