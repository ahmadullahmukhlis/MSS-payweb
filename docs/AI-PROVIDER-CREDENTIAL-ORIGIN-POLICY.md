# Explicit AI provider endpoint origin validation

Construct an OpenAI-compatible client using a trusted HTTPS origin allowlist and disabled redirects. The allowlist must be deployment-controlled. This is not a general SSRF defense against DNS rebinding or compromised hosts.

Run `pytest tests/test_ai_provider_credential_origin_policy.py`.
