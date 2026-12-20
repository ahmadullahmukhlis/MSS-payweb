# Support configurable pagination parameters and bounded trusted link URLs

Existing API enhancement; review stricter input validation.

## Regression contracts
1. first
2. last
3. custom
4. replace
5. preserve
6. duplicate names
7. bad name
8. bad port
9. control
10. query limit

Run `pytest tests/test_api_link_header_pagination.py tests/test_api_link_header_pagination_b52.py`.
