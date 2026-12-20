# Strengthen migration revision gates for bounded exact deployment head contracts

Updates existing framework functionality. New optional parameters preserve the default calling convention.

```python
require_revisions(db,['revision_a','revision_b'])
```

## Regression contracts
1. exact heads
2. missing head
3. unexpected head
4. both differences
5. required
6. required failure
7. scalar rejected
8. duplicates
9. invalid revision
10. inventory bound

Run `python -m pytest tests/test_database_migration_version_gate.py tests/test_database_migration_version_gate_b42.py`.
