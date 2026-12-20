# Add locale coverage audits with placeholder parity and explicit completeness checks

Existing API enhancement.

```python
translator.audit(['ps','fr'],reference='en',require_no_extra=True)
```

## Regression contracts
1. missing
2. extra
3. placeholder
4. incomplete
5. complete
6. extra allowed
7. extra disallowed
8. custom reference
9. normalized
10. duplicate

Run `pytest tests/test_localization_b48.py`.
