# Inertia protocol header validation

The Inertia renderer rejects duplicate protocol control headers, control characters and values over 8192 characters before resolving shared, lazy or deferred props. This prevents ambiguous partial reload, version and merge selection. Send comma-separated property names in a single header. Invalid requests receive an empty 400 response with no-store. This is adapter-level validation; reverse proxies should also enforce header limits and avoid combining conflicting duplicate headers.
