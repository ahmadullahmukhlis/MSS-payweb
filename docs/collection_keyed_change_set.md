# Add bounded keyed collection change sets with field-level comparison

Opt-in API; existing defaults unchanged.

```python
from pyweb.collection_keyed_change_set import keyed_changes
keyed_changes([{"id":1,"name":"A"}],[{"id":1,"name":"B"}],identity="id",fields=["name"])
```

## Behavior contracts
1. created
2. deleted
3. unchanged
4. updated fields
5. untracked fields ignored
6. order
7. duplicate identity
8. missing comparison field
9. boolean identity
10. record budget

Run `python -m pytest tests/test_collection_keyed_change_set.py`.
