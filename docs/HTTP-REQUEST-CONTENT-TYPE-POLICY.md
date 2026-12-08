# Route-level request media type enforcement

Install as a dependency on body-consuming routes. The policy checks declared media types, not the validity or size of the body. It does not replace schema validation.

Run `pytest tests/test_http_request_content_type_policy.py`.
