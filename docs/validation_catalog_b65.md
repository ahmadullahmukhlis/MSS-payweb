# Add ten declarative validation rules for canonical encodings and typed values

SHA-1 syntax validation does not recommend SHA-1 for cryptographic security. Origin validation checks syntax, not reachability or trust.

Ten regression cases.

Run `pytest tests/test_validation_catalog.py tests/test_validation_catalog_b65.py`.
