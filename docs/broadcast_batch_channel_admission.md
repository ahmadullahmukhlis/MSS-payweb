# Add bounded all-or-nothing channel subscription admission

Opt-in API; existing defaults unchanged.

```python
from pyweb.broadcast_batch_channel_admission import authorize_channels
# Authorize with existing ChannelPolicy before registering subscriptions.
# authorize_channels(policy, user, ["user.1","public"])
```

## Behavior contracts
1. allowed
2. multiple
3. foreign denied
4. mixed denied
5. anonymous
6. unknown
7. duplicate
8. empty
9. budget
10. scalar rejected

Run `python -m pytest tests/test_broadcast_batch_channel_admission.py`.
