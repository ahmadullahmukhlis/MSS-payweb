# Enforce subscription lifetime and timeout checks on authorized Reverb consumers

Existing module enhancement. Review new validation boundaries when upgrading.

```python
# with subscribe_channel(transport,user,'room',authorize) as subscription:
#     event=subscription.receive(timeout=1)
```

## Regression contracts
1. allowed
2. closed scope
3. denied no open
4. invalid ready timeout
5. invalid receive timeout
6. zero timeout
7. revocation before read
8. revocation after read
9. cleanup exception
10. guest denied

Run `python -m pytest tests/test_reverb_subscribe_policy.py tests/test_reverb_subscribe_policy_b43.py`.
