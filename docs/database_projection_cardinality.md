# Add checked ORM projections with explicit row cardinality contracts

Opt-in API; existing defaults unchanged.

```python
from pyweb.database_projection_cardinality import exactly_one
# Supply an existing ORM query scoped to the intended records.
# exactly_one(query, ["id", "name"])
```

## Behavior contracts
1. exactly one
2. missing one
3. excess one
4. optional empty
5. optional present
6. minimum
7. maximum
8. stable rows
9. invalid limits
10. invalid column

Run `python -m pytest tests/test_database_projection_cardinality.py`.
