# Add named resource authorization with explicit deny overrides

Opt-in API; existing defaults unchanged. Use server-defined policy configuration.

```python
from pyweb.authorization_named_action_registry import NamedActions,ActionPolicy
actions=NamedActions({"edit":ActionPolicy((lambda user,owner:user==owner,))})
actions.require("edit",1,1)
```

## Behavior contracts
1. all permit
2. all denial
3. any mode
4. deny override
5. nonboolean deny fails closed
6. no denial
7. guest
8. unknown
9. require
10. resource forwarded

Run `python -m pytest tests/test_authorization_named_action_registry.py`.
