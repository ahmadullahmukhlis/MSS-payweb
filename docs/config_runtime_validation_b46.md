# Validate production database dialect and HTTPS CORS authority

Existing module enhancement; review stricter validation boundaries.

```python
validate_production(settings)
```

## Regression contracts
1. valid
2. local
3. debug
4. sqlite driver
5. invalid url
6. missing database
7. https port
8. invalid port
9. empty userinfo
10. control origin

Run `python -m pytest tests/test_config_runtime_validation.py tests/test_config_runtime_validation_b46.py`.
