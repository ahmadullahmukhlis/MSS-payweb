# HTTP API response contract testing

Use in pytest with existing Application and TestClient. Validate expected status, JSON media type and strict response schemas. Sensitive endpoints can also be checked for no-store. This tests selected contracts, not all aspects of API compatibility or cache security.

Run `pytest tests/test_http_api_contract_testing.py`.
