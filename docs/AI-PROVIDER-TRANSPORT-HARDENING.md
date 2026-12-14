# AI provider transport hardening

OpenAICompatible now validates its base URL using the framework's trusted-service URL policy, rejects embedded credentials, query/fragment components, malformed ports and control characters, and validates bearer credential syntax. Every provider POST explicitly disables redirects even when the caller supplies an HTTPX client configured to follow them. HTTPS and exact loopback HTTP remain supported.

This is not an SSRF sandbox: configure provider origins through trusted administrator settings, never an end-user URL. Use checked_provider with an explicit HTTPS origin allowlist for stricter deployments. No real provider requests are needed for the MockTransport tests.
