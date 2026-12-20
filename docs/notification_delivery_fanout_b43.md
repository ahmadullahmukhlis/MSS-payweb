# Add bounded notification channel selection and explicit negative delivery acknowledgement

Existing module enhancement. Review new validation boundaries when upgrading.

```python
fanout(channels,recipient,message,selected=['mail'])
```

## Regression contracts
1. default order
2. selected order
3. deduplicate
4. false ack
5. none ack
6. exception isolated
7. no partial on invalid
8. scalar rejected
9. selection budget
10. empty selection

Run `python -m pytest tests/test_notification_delivery_fanout.py tests/test_notification_delivery_fanout_b43.py`.
