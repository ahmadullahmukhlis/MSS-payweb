# Outbound HTTP origin allowlist

Wrap a trusted httpx client with OriginPolicy for explicit HTTPS origin restrictions and disabled redirects. Use trusted static origin configuration; DNS rebinding, proxies, transport overrides and private-address access require separate network controls. This is not a complete SSRF defense.

Run `pytest tests/test_http_client_origin_policy.py`.
