# Add negotiated representation selection with bounded request preferences

Opt-in API; existing defaults unchanged.

```python
from pyweb.http_representation_selection import Representation, select_representation
select_representation([Representation("json", "application/json", "en")], accept="application/json")
```

## Behavior contracts
1. default order
2. media
3. language
4. combined
5. explicit rejection
6. weighted
7. duplicate name
8. bounded inventory
9. header limit
10. vary headers

Run `python -m pytest tests/test_http_representation_selection.py`.
