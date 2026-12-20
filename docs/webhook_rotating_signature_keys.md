# Add bounded webhook verification key rotation with retirement windows

Opt-in API; existing defaults unchanged.

```python
from pyweb.webhook_rotating_signature_keys import WebhookKey, RotatingWebhookKeys
# Use dedicated secrets and trusted clock; claim replay IDs separately.
# keys=RotatingWebhookKeys({"current":WebhookKey(secret,starts,ends)})
```

## Behavior contracts
1. valid
2. overlap
3. wrong key
4. unknown key
5. tampered body
6. expired key
7. future key
8. stale timestamp
9. short key
10. invalid window

Run `python -m pytest tests/test_webhook_rotating_signature_keys.py`.
