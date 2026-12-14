# Frontend API operation ID uniqueness audit

Run before generating frontend API clients to identify ambiguous operation identifiers. This checks the generated OpenAPI schema, not route authorization or endpoint behavior.

Run `pytest tests/test_frontend_api_operation_id_audit.py`.
