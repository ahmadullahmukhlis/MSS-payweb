# Add explicit purpose-scoped storage disk selection

Opt-in API; existing defaults unchanged.

```python
from pyweb.storage_purpose_disk_registry import PurposeDisks
PurposeDisks(registry,{"reports":"private"}).disk("reports")
```

## Behavior contracts
1. mapped disk
2. disk name
3. unknown denied
4. explicit fallback
5. invalid purpose
6. invalid fallback
7. unknown mapping
8. empty mapping
9. snapshot mapping
10. default not implicit

Run `python -m pytest tests/test_storage_purpose_disk_registry.py`.
