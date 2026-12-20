# Add canonical embedding inventory fingerprints for release comparisons

Opt-in API; existing defaults unchanged.

```python
from pyweb.ai_embedding_inventory_digest import embedding_digest
embedding_digest([{"id":"a","text":"hello","vector":[1,2]}],dimension=2)
# Fingerprints detect changes but are not authenticated signatures.
```

## Behavior contracts
1. deterministic
2. order independent
3. text changes digest
4. vector changes digest
5. id changes digest
6. count
7. duplicate
8. dimension
9. nonfinite
10. byte budget

Run `python -m pytest tests/test_ai_embedding_inventory_digest.py`.
