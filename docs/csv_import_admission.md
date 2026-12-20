# Add bounded CSV import with exact header and row contracts

Opt-in API in `pyweb.csv_import_admission`. Existing defaults are unchanged.

```python
from pyweb.csv_import_admission import admit_csv
admit_csv("id,name\n1,Alice\n", header=["id", "name"])
```

## Behavior coverage
1. valid records
2. quoted delimiter
3. header only
4. header order
5. row width
6. row budget
7. byte budget
8. cell budget
9. blank policy
10. malformed quote

Run: `python -m pytest tests/test_csv_import_admission.py`.
