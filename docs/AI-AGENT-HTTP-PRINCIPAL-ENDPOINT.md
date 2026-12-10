# Authenticated bounded AI agent endpoint

Mount with a trusted principal-specific registry and an admission callback that atomically enforces quotas. Use read-only agent tools only. Configure request deadlines and provider cost limits independently; no live provider is used in the tests.

Run `pytest tests/test_ai_agent_http_principal_endpoint.py`.
