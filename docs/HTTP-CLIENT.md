# Fluent HTTP client

ServiceHttp uses the existing HTTPX dependency and a trusted service base URL. HTTPS is required outside loopback development. Use a server-configured base URL, never one supplied by a user or model. This is not an SSRF sandbox; enforce outbound network policy, trusted DNS, and an explicit endpoint allowlist where needed.

    from pyweb.http_client import ServiceHttp

    with ServiceHttp('https://api.example.org/v1') as service:
        response = service.with_token(token).timeout(10).retry(3).get('/orders')
        response.raise_for_status()
        orders = response.json()

Fluent options create new wrappers sharing the original client. Close the owner only when all variants have finished. Injected clients are caller-owned. Redirects are disabled, including for injected clients. The wrapper returns native HTTPX responses; HTTP errors are not automatically thrown. Retry is bounded and applies only to bodyless GET, HEAD and OPTIONS, selected network errors and HTTP 429/502/503/504. The delay is fixed, with no automatic Retry-After handling; non-read operations never retry automatically. HTTPX timeout is per I/O phase rather than an overall request deadline. Responses are buffered by HTTPX; apply upstream payload limits or use explicit streaming for large downloads. MockTransport tests require no live network. Pools, batch requests, streaming and richer HTTP fakes remain future work.
