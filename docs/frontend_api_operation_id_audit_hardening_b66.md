# Bound OpenAPI operation inventory and validate operation identifiers

- Reject whitespace IDs
- Reject control characters
- Bound operation IDs
- Reject numeric ID
- Reject missing ID
- Validate paths mapping
- Validate operation mapping
- Ignore nonoperation metadata
- Enforce uniqueness gate budget
- Reject boolean budget

Run `python -m pytest tests/test_b66_frontend_api_operation_id_audit.py -q`. Review stricter input contracts before deployment.
