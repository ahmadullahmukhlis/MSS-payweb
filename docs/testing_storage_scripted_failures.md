# Add deterministic per-operation storage fault injection schedules

Opt-in API; existing defaults unchanged.

```python
from pyweb.testing_storage_scripted_failures import ScriptedStorage
storage=ScriptedStorage(real_storage,{'put':[1]})
```

## Behavior contracts
1. first failure
2. retry success
3. later failure
4. independent counters
5. passthrough
6. snapshot
7. snapshot copy
8. unknown operation
9. zero index
10. duplicate index

Run `python -m pytest tests/test_testing_storage_scripted_failures.py`.
