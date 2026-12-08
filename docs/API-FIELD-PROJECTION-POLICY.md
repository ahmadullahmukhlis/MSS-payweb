# Authorized API field projection

Apply to already authorized response records using a server-defined field allowlist. Unknown fields fail closed. Nested objects require separate serialization and authorization; never pass sensitive nested values merely because their parent field is allowed.

Run `pytest tests/test_api_field_projection_policy.py`.
