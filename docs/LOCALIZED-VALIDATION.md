# Composable validation

Import rules from `pyweb.localized_validation`. Pass a mapping of field names to rule lists to `validate`. The returned mapping contains all failed rules, grouped by field. Supply a locale-specific mapping of rule names to translated messages.

```python
from pyweb.localized_validation import validate, required, string, max_length
errors = validate({"name": "Ada"}, {"name": [required(), string(), max_length(100)]})
```

Available rules: required, string, integer, boolean, min_length, max_length, minimum, maximum, one_of, pattern and nullable. Missing values are treated as None. This API is opt-in; it does not replace FastAPI request validation. Only use trusted regular expressions.
