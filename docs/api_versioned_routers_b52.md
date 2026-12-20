# Validate API version prefixes and select most specific sunset metadata

Existing API enhancement; stricter inputs may reject legacy configuration.

## Regression contracts
1. route
2. duplicate
3. sunset
4. boundary
5. specific
6. missing
7. naive
8. invalid router
9. bad prefix
10. boolean version

Run `pytest tests/test_api_versioned_routers.py tests/test_api_versioned_routers_b52.py`.
