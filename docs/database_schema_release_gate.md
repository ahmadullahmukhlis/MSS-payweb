# Compose table and primary key checks into deployment schema gates

Opt-in API; existing defaults unchanged.

```python
from pyweb.database_schema_release_gate import schema_gate
schema_gate(db,tables={"users":["id","name"]},primary_keys={"users":["id"]}).require()
```

## Behavior contracts
1. ready
2. missing table
3. missing column
4. wrong key
5. gate failure
6. gate success
7. unknown key table
8. duplicate column
9. empty tables
10. key subset

Run `python -m pytest tests/test_database_schema_release_gate.py`.
