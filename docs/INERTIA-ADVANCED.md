# Additional Inertia v2 integration

This module extends the existing adapter without changing its default React installation or database schema. Existing applications must already have the browser-session and session-flash tables to use SessionInertia.

## Once props and infinite-scroll metadata

Use the v2 client supporting these protocol features. Only cache public, non-sensitive data, and authorize every request independently of client-supplied cache headers.

    from pyweb.inertia import Inertia
    from pyweb.inertia_extras import once, scroll

    inertia = Inertia()
    # Inside an authenticated, authorized synchronous route:
    # load_catalog and load_page are trusted application callbacks.
    return inertia.render(request, 'Catalog/Index', {
        'catalog': once(load_catalog, cache_key='public_catalog',
                        expires_at=expiration_in_unix_milliseconds),
        'posts': scroll(load_page, current=2, previous=1, next=3,
                        page_name='page', match='id'),
    })

The once descriptor emits onceProps metadata with an optional absolute expiration in milliseconds. It skips a known cached key only on Inertia requests, not full HTML visits. Explicitly requested partial data, reset, fresh=True, expired descriptors or history clearing force resolution when selected. Custom keys must be unique within a page and represent the same public data across pages. This is client reuse, not a server data cache or an authorization mechanism.

Scroll accepts an application-provided dictionary containing a data array and explicit positive integer page numbers. It emits scrollProps and merge metadata for the data array. The v2 client can request prepend or append; reset suppresses merging. Supply valid pagination numbers from the actual query. Cursor-based infinite scrolling and nested paginator paths are not included. Automatic intersection-observer loading requires the client InfiniteScroll component; the existing demo continues to use explicit load-more buttons. Test actual client integration before relying on it.

## Validation redirects and named error bags

    from pyweb.inertia_extras import SessionInertia
    from pyweb.session_flash import SessionFlash

    inertia = SessionInertia(SessionFlash(auth.sessions), bags=('profile',))
    inertia.install_validation(app, {'/profile/update': '/profile'})

Use only for trusted, explicitly configured, session-authenticated form routes. The route itself must enforce authentication, authorization and CSRF, including on successful mutation. The flash store separately enforces session and CSRF on writes. Existing applications should keep the normal FastAPI validation handler for API-only endpoints. The optional installer replaces the application-level RequestValidationError handler; integrate any custom handler before adopting it.

For selected Inertia mutations the exception handler stores bounded generic field errors, never submitted values or exception messages, and sends a 303 to the configured local destination. Unknown requested error bags are rejected. The trusted route can also call inertia.invalid(request, '/profile', {'name': 'Required'}). Do not pass raw user input or sensitive text as error messages. The target is not inferred from Referer.

Flash is session-isolated, one pending error payload per session, with the target path/query checked atomically before consumption. A GET version conflict, prefetch, partial reload or unrelated page does not consume it. A later full visit to the intended target receives errors, and a subsequent visit receives an empty errors map. Avoid prefetch and partial visits for validation redirect destinations; a client that reuses prefetched data may not immediately request the flash. Concurrent forms in one session can overwrite the pending payload; the named bag scopes the client error keys, not separate concurrent server-side queues. Invalid or expired sessions are rejected. A render error after flash consumption can lose those errors. This is not anonymous-session support or automatic error handling for all third-party form libraries.

## Optional server-rendered markup

    from pyweb.inertia import Inertia
    from pyweb.inertia_ssr import NodeRenderer

    inertia = Inertia(ssr=NodeRenderer('/absolute/trusted/renderer.mjs'))

The opt-in renderer executes a fixed trusted Node script (no shell), supplies the page object as JSON on stdin, and expects a UTF-8 HTML fragment on stdout. It is invoked only for initial HTML GETs, never Inertia JSON visits. Input and accepted output are limited to 1 MiB; the timeout defaults to three seconds. The process output is buffered before size checking, so never use untrusted scripts or expose renderer selection to users. A renderer failure falls back to the client shell. Trusted Python callbacks returning Markup are also supported. The renderer must escape data and never produce attacker-controlled raw HTML, and must not independently load secrets. Limit request rate, process resources and concurrency in deployment. This is a local renderer bridge, not a complete official framework SSR server or hydration bundle. Supply your own compiled React/Vue/Svelte renderer and compatible client hydration entry point; the provided starters remain client-rendered.

## Starter selection

    pyweb inertia:install --frontend react
    # OR --frontend vue
    # OR --frontend svelte
    cd inertia-demo
    npm install
    cd ..
    pyweb inertia:build
    pyweb serve

Select one per project; the installer will not overwrite an existing inertia-demo directory. The Vue 3 and Svelte 5 starters use the official v2 client adapters, with the existing deferred and optional data, list merging/reset and SPA navigation demonstration. React remains the default. Angular, Next, Nuxt and other existing non-Inertia starters are unchanged.

## Verification

Sixteen focused tests passed locally: eight prior adapter tests and eight additional cases (including parameterized Vue and Svelte scaffold checks). The new tests cover once reuse/refresh/expiry, directional scroll metadata, SSR fallback and a real Node renderer subprocess, and actual SQLite session-backed validation redirects with CSRF and isolation. Feature files and test blobs match the local tested files. The repository could not be cloned directly in the local environment; database/auth dependencies were mirrored, and the full repository test suite is not verified. The CI matrix runs the real npm build and existing Chromium navigation test for all three starters. Those builds, full regression CI, actual automatic infinite-scroll client behavior and framework-specific SSR hydration are not verified locally.

Protocol reference: https://inertiajs.com/docs/v2/core-concepts/the-protocol
