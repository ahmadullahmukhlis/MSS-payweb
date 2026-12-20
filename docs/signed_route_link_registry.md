# Add named signed link registry with route-specific query contracts

Opt-in API; existing defaults unchanged.

```python
from pyweb.signed_urls import SignedURLs
from pyweb.signed_route_link_registry import SignedRoute, SignedRouteRegistry
# Use a dedicated secret of at least 32 bytes from application configuration.
def links(secret):
    return SignedRouteRegistry(SignedURLs(secret,scope="downloads"),{"receipt":SignedRoute("/receipt",("id",))})
```

## Behavior contracts
1. roundtrip
2. optional field
3. required field
4. unknown parameter
5. unknown route
6. cross route
7. method restriction
8. tamper
9. duplicate path
10. ttl policy

Run `python -m pytest tests/test_signed_route_link_registry.py`.
