# Temporary signed URLs

Use a dedicated randomly generated secret of at least 32 bytes, loaded from server configuration, and a fixed application/purpose scope. SignedURLs uses PyWeb's existing HMAC-based Signer and binds the method, path, canonical query and expiry.

    from fastapi import Depends, Response
    from pyweb.signed_urls import SignedURLs

    links = SignedURLs(signing_key, scope='myapp:reports')
    link = links.temporary('/reports/42', {'format':'pdf'}, ttl=300)

    @app.get('/reports/{id}')
    def report(id: int, response: Response, params=Depends(links.require)):
        response.headers['Cache-Control'] = 'no-store'
        # Check record visibility / entitlement before returning any data.
        return {'id': id, 'format': params['format']}

The returned URL is relative. Use only a server-configured trusted origin when creating an absolute URL; do not trust the incoming Host header. Supported paths use unreserved ASCII characters and slash; encoded paths, parent segments, duplicate query keys and non-GET methods are rejected. Query ordering does not affect validity. The dependency requires ASGI raw_path support, and the configured route path must match the path delivered to the app (reverse-proxy prefix rewriting is not automatically handled). Query strings and the signed payload are not encrypted. Signed links are replayable bearer capabilities until expiry: do not log them, avoid secrets in their query, use TLS, set no-store and appropriate referrer policy, and apply explicit authorization for sensitive resources. This does not implement single-use links or account-bound revocation. Tests cover expiry, tampering, key/scope binding and FastAPI integration.
