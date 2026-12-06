# Declarative validation

```python
from pyweb.validation import Validator
validator = Validator({
    'name': 'required|string|min:2|max:100',
    'email': 'required|email',
    'enabled': 'sometimes|required|boolean',
}, reject_unknown=True)
validated = validator.validate_http(payload)
```

Rules support required, sometimes (skip missing fields), nullable, string, integer, boolean, array, object, numeric, email (basic syntax check, not deliverability), min/max (length or numeric value), in (comma-separated string choices), same (matching another input field), and custom Rule(check, message) callbacks. Types are strict JSON types, without coercion. Each field stops at its first failure. The default drops undeclared fields; reject_unknown rejects them. Only top-level fields are projected; nested objects need a dedicated schema (for example Pydantic). Rules are trusted developer configuration, not user input. Never include passwords or tokens in custom error messages. Validation is not authorization; database uniqueness still requires constraints. validate_http raises HTTP 422 using the FastAPI detail envelope. The existing Pydantic request API remains supported.
