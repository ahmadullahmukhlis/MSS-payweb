# File-based pages (Folio-inspired)

Mount page_router from pyweb.page_routes on a trusted, application-owned template directory at startup. Files ending in .html become GET routes. index.html maps to its containing directory, [slug].html introduces a string path parameter, and files/directories starting with underscore or dot are excluded from route discovery. Static segments take precedence over dynamic segments; duplicate route shapes fail during setup.

    app.include_router(page_router('resources/pages',
        authorize=lambda request, page, params: is_allowed(request, page, params),
        context=lambda request, page, params: {'title': 'My app'}),
        prefix='/pages')

The templates receive params plus trusted application context. All pages require an explicit synchronous authorization callback; a public-only site may deliberately return True. For private pages, authenticate the request and authorize its resource and tenant in that callback. A denial returns 404. Template expressions use Jinja autoescaping; do not mark untrusted content safe. Pages are no-store by default. Mount under a dedicated prefix and avoid collisions with independently registered routes. Templates are trusted code: do not accept uploaded templates or user-selected roots. Route discovery is not a filesystem sandbox; deploy the entire template tree as trusted, immutable application code.

This is a file-based HTML routing subset, not full Laravel Folio parity. Route-specific middleware declarations, named model binding, nested layouts, route caching, custom verbs, and optional/catch-all parameters are not supplied by this module. Existing explicit routers remain unchanged. Tests cover static and dynamic paths, policy checks, escaping, collisions and symlink rejection.
