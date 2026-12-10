# Frontend API operation compatibility diff

Compare trusted OpenAPI snapshots in frontend client CI. Detects removed route methods and renamed operation IDs. It does not detect schema, authentication, response or behavioral incompatibilities; use a full compatibility checker for release gating.

Run `pytest tests/test_frontend_api_contract_breaking_diff.py`.
