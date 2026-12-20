# Add bounded response inventory secret leakage regression checks

Opt-in API; existing defaults unchanged. Use server-defined policy configuration.

```python
from pyweb.testing_response_privacy_inventory import assert_private_responses
# assert_private_responses([response1,response2],["synthetic-secret-marker"])
```

## Behavior contracts
1. safe response
2. multiple
3. body leak
4. header leak
5. second response
6. duplicate headers
7. empty markers
8. scalar marker
9. body budget
10. response budget

Run `python -m pytest tests/test_testing_response_privacy_inventory.py`.
