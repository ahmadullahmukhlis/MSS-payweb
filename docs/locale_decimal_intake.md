# Add exact localized decimal intake with explicit digit and grouping policy

Opt-in API in `pyweb.locale_decimal_intake`. Existing defaults are unchanged.

```python
from pyweb.locale_decimal_intake import parse_local_decimal
parse_local_decimal("۱۲۳٫۴۵", system="arabext", separator="٫", group="٬")
```

## Behavior coverage
1. ascii grouping
2. arabext digits
3. arab digits
4. negative
5. bad grouping
6. mixed digits
7. exponent rejected
8. scale budget
9. digit budget
10. separator collision

Run: `python -m pytest tests/test_locale_decimal_intake.py`.
