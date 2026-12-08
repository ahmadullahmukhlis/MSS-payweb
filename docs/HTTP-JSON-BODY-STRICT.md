# Strict JSON request parsing

Use in endpoints that consume the raw request body rather than FastAPI's automatic body parsing. Rejects duplicate fields and nonfinite JSON constants. Follow with schema validation; enforce proxy-level body limits as well.

Run `pytest tests/test_http_json_body_strict.py`.
