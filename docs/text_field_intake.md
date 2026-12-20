# Add bounded normalized text field intake for form data

Opt-in API in `pyweb.text_field_intake`. Existing defaults are unchanged.

```python
from pyweb.text_field_intake import normalize_fields
normalize_fields({"name": " Alice "}, fields=["name"], strip=True)
```

## Behavior coverage
1. nfc
2. newlines
3. trim opt in
4. unknown field
5. required field
6. utf8 budget
7. control rejection
8. blank policy
9. type rejection
10. non mutating

Run: `python -m pytest tests/test_text_field_intake.py`.
