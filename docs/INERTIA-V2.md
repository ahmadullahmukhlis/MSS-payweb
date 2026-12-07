# Inertia v2 response adapter

PyWeb retains the existing Inertia.render(request, component, props) and React starter APIs. This extension targets the installed starter's Inertia v2 protocol, not Inertia v3. No migration is required.

## Request-scoped data and deferred properties

Example in a synchronous trusted FastAPI route:

    from pyweb.inertia import Inertia, lazy, optional, always, deferred, merge, deep_merge
    inertia = Inertia('/inertia-assets/app.js', version='build-id',
        shared=lambda request: {'appName': 'PyWeb'}, encrypt_history=True)

    def page(request):
        return inertia.render(request, 'Orders/Index', {
            'orders': lazy(load_authorized_orders),
            'extra': optional(load_authorized_extra),
            'permissions': deferred(load_authorized_permissions, 'details'),
            'settings': deferred(load_authorized_settings, 'details'),
            'csrf': always(load_csrf_token),
            'items': merge(load_authorized_page, match='id'),
        })

The callbacks above are placeholders for application-defined trusted synchronous functions. Authenticate and authorize every route and every data loader, including partial and deferred requests. Do not put secrets, bearer tokens, passwords or private server-only values in props. If using cookie authentication, configure the existing session/CSRF middleware and an appropriate token delivery mechanism separately; the response adapter is not authentication or CSRF middleware.

A plain callable or lazy(fn) resolves only when selected. optional(fn) is excluded on full visits; it resolves when requested in a matching partial visit, including an except-only request that does not exclude it. always(value) bypasses partial filtering. deferred(fn, group) returns a group descriptor on full visits, and resolves on selected partial requests. The official client issues those requests; this server adapter does not execute work asynchronously in the background. Props may be plain JSON-compatible values or synchronous loaders. Page-specific props override shared props by top-level key. Shared providers are called once per rendered request, not cached globally. Avoid expensive work in the shared provider itself; use lazy loaders instead. Unsupported awaitables are rejected. This implementation supports top-level keys, not arbitrary nested dot-path selection or nested prop wrappers.

## Merge metadata

merge(value) marks an array for append, merge(value, prepend=True) for prepend, and deep_merge(value) for recursive client merging. Optional match='id' on array merge sends root-level matching metadata. X-Inertia-Reset suppresses merging of the named root prop. Matching partial visits alone emit merge metadata. The official client performs actual array/object merging. Full visits replace props. The adapter does not implement nested merge paths, infinite-scroll descriptors, or once-prop caching. Never merge authorization-sensitive client data as a substitute for backend authorization.

## Validation, history and redirects

render(..., errors={'name': 'Required'}) exposes the explicit trusted error mapping as an always-included errors prop; use errors={} to clear it. For a real form, use the existing SessionFlash explicitly to carry validated errors through a redirect, and consume them on the intended GET after checking the asset version. This module does not automatically convert FastAPI validation exceptions into session errors, implement named error bag selection, or reflash on version conflicts. Do not include submitted secret values or exception internals in errors. Applications must apply CSRF checks and validation before any mutation.

render(..., clear_history=True, encrypt_history=True) supplies the v2 history flags for client handling. These flags are not server encryption and must not be used as justification to expose secrets. Use a secure context for client-side history encryption. status_code supports explicit error page rendering. Call redirect(request, '/target') for a local redirect (303 after unsafe methods, 302 for GET/HEAD); location(request, '/target') issues the Inertia 409 location protocol for a full reload or a regular redirect for HTML clients. Only local absolute paths are supported, including for assets. External URLs, scheme-relative paths, control characters and backslashes are rejected. The version mismatch check occurs before shared and lazy prop resolution; GET mismatch returns 409 and a same-origin location. It is not route middleware and cannot prevent side effects that a controller already performed.

All page responses are no-store and vary by X-Inertia. The HTML shell uses escaped JSON in the data-page attribute; it is not server-side rendering of React. Trusted template and data sources remain required. Unknown component names and dangerous top-level prop keys are rejected. Bound request header sizes are checked. No global middleware rewrites redirects or all error responses; opt in to helpers at each route.

## React starter

    pyweb inertia:install
    cd inertia-demo
    npm install
    cd ..
    pyweb inertia:build
    pyweb serve

Open /inertia. The updated starter demonstrates deferred props, optional partial reloads, list append with matching IDs, reset, and navigation to /inertia/about. The version is calculated from all files in the dedicated trusted build directory at app startup; restart the app after a deployment. Keep only build artifacts there. Existing installed starters are not overwritten automatically. Review and apply changes from the updated installer manually or generate a disposable new project. React remains the supported Inertia starter; other framework frontend starter kits are unchanged.

Eight local tests passed for the exact committed adapter, starter and focused protocol test files. They exercise HTML escaping, JSON responses, lazy/optional/always and grouped deferred resolution, merge/reset metadata, shared data, history flags, redirects, version mismatch before resolution, error responses, starter routes and asset changes. The expanded CI installs the actual npm client, compiles it and checks HTML boot, deferred/optional loads, append/reset and SPA navigation in Chromium. Local npm dependencies were not cached; the actual build, real browser and full framework regression suite remain unverified until CI passes.

Protocol reference: https://inertiajs.com/docs/v2/core-concepts/the-protocol
