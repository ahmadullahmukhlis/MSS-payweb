# Add bounded record batch admission with unique identities

Opt-in API in `pyweb.validation_record_intake`. Existing defaults are unchanged.

```python
from pyweb.validation_record_intake import admit_records
admit_records([{"id": 1}], required=["id"], allowed=["id"], identity="id")
```

## Behavior coverage
1. valid records
2. empty records
3. required identity
4. unknown key
5. duplicate identity
6. boolean identity
7. row limit
8. invalid row
9. field validator
10. copies rows

Run: `python -m pytest tests/test_validation_record_intake.py`.
