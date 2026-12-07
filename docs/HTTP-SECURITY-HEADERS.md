# http-security-headers

Opt-in APIs in `pyweb.http_security_headers`.

Explicit response-header builders, not automatic middleware. HSTS is for HTTPS deployments only; CSP must be designed and tested for the app.

- `nosniff`
- `frame_options`
- `referrer_policy`
- `hsts`
- `cross_origin_opener`
- `cross_origin_resource`
- `cross_origin_embedder`
- `permissions_deny`
- `csp`
- `no_index`
- `no_download_cache`
- `merge_headers`

Run `python -m pytest -q tests/test_http_security_headers.py`.
