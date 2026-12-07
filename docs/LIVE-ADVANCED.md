# Advanced stateful reactive components

Use AdvancedLive (a compatible subclass of LiveComponents) for advanced features. New projects include migrations 0012 and 0013. Existing projects copy docs/upgrade/0013_live_uploads.py into database/migrations and run pyweb migrate. Update the packaged public/pyweb-live.mjs from the trusted framework template (review and back up customizations; components:live-install refuses overwrites). Keep the existing /pyweb/live.mjs static route. No changes are required for legacy stateless components or applications using the default LiveComponents API.

## Lifecycle

    from pyweb.live_advanced import AdvancedLive, Lifecycle
    live = AdvancedLive(db, authorize, identity)
    live.register('counter', State, template, mount, render,
        bindings=('label',), actions=actions,
        lifecycle=Lifecycle(hydrate=on_hydrate, updating=before_update,
                            updated=after_update, dehydrate=before_persist),
        url_fields=('label',), stream=read_only_events)

Hooks have signature (user, state, patch, session) and must return a valid state model synchronously. hydrate runs after loading stored state; updating and updated surround the validated patch when nonempty; dehydrate runs after action execution and before final state serialization. They run in the same transaction as the optimistic version change. Mount remains a separate initial-state callback; dehydrate is not called on mount. Hook patch dictionaries are copies of the submitted patch, not permissions. Never use unvalidated patch values for side effects. Keep hooks idempotent and perform only transactional changes using the supplied session. A failure rolls back the transition. Synchronous callbacks returning awaitables are rejected by advanced render and lifecycle hooks.

## Nested view fragments and slots

    live.register_fragment('badge', '<b>{{ value }}: {{ slot }}</b>',
        lambda user, props: {'value': props['value']},
        lambda user, props: True)

Use fragment('badge', {'value': label}, 'slot text') in a trusted Jinja component template. Each fragment has its own explicit authorization policy, context callback and escaped template. Nested fragment rendering is capped at 32 invocations per view. Slots are escaped text, not arbitrary client-provided markup; only trusted server templates can produce Markup. These are nested server-rendered view fragments sharing the parent's state/action lifecycle, NOT independently mounted child components or full named HTML slot support.

## Browser integration

    const component = mountLive(root, 'counter', tokenProvider,
        {morph:true, urlPrefix:'counter'});
    await component.mount();

Explicit data-pyweb-key sibling keys reuse matching unique elements of the same tag/namespace and update their attributes and descendants; unkeyed children are replaced. Depth is limited to 32. Existing explicit preserve islands retain their old behavior. Use keys for trusted HTML elements, not complex third-party widgets or namespace-sensitive SVG. This is bounded keyed reconciliation, not a general DOM morphing engine.

URL fields must be declared public bound scalar fields; never include credentials or personal data. The server projects only those fields, limited to 512 JSON characters, JS-safe integers, strings, booleans or null. The browser reads matching JSON-valued query parameters on mount and validates them by an ordinary sync transition, then writes accepted values with history.replaceState. Set a distinct prefix per component. Use component.restoreUrl() explicitly for history/navigation integration; no automatic popstate listener. Other query parameters are retained. Invalid URL input may leave a mounted instance with rejected pending state; destroy/remount deliberately after correcting it. URL query strings may be logged by proxies and browsers.

For optimistic text previews, mark a unique text-only target with data-pyweb-optimistic="count" outside preserved islands. Use component.previewAction('increment', {}, 'count', '1'). It sets textContent immediately and restores the previous value if the action rejects and the same node remains. Successful server rendering is authoritative. A network error may occur after server commit; do not automatically retry. This is optimistic presentation, not client-side authoritative state.

## Temporary binary uploads

    token = await component.upload(file);
    await component.action('consume', {token});

The upload endpoint accepts application/octet-stream with a default 4 MiB decoded limit (configurable up to 8 MiB). It checks authentication, explicit upload policy, live instance ownership and expiry before reading and again before storing. The body is received incrementally with a size cap but materialized in memory for storage. It is not a resumable/chunked storage protocol. Files are stored in a private database table (MySQL MEDIUMBLOB; PostgreSQL BYTEA), with a random ID and expiration no later than the parent instance or the configured 60–3600-second upload TTL. No filename, MIME assertion or public file URL is recorded. The application must validate actual content before persisting it elsewhere. The browser returns only the opaque upload token. In an action handler use live.consume_upload(session,user,data.token). The current server-owned instance context, user and expiry are checked; the claim and deletion occur in the same transaction as the action, so rollback restores availability and successful consumption cannot be repeated. Do not commit independently or pass the session to another request. Apply authentication, CSRF, edge size/time limits, per-user quotas, rate limits and encrypted storage as appropriate. No hard database byte quota or automatic malware scanner is provided. Run:

    pyweb components:uploads-prune
    pyweb components:prune

Both are explicit retention commands. Schedule them; no background deletion is implicit. Temporary upload storage is not a permanent file storage service.

## Read-only streaming

Register a trusted stream callback (user, state) returning an iterable of plain strings. The GET stream endpoint checks the stream policy and owner, takes a snapshot and releases the database transaction before streaming up to 64 JSON-encoded text frames, each at most 8192 UTF-8 bytes. The callback must be read-only and bounded; no action transition or version mutation is performed. The client exposes await component.stream(text => output.textContent += text), with same-origin authenticated fetch, bounded frame parsing and abort on destroy. Access is checked at stream start, not continuously. Use proxy timeouts and bounded callbacks; a blocking generator can delay cancellation. Errors after headers may end the stream early. No reconnect, resumable cursor, streamed mutation or WebSocket transport is provided.

## Verification

Eight focused Python tests (three advanced cases and five previous reactive tests) and three Node unit tests passed locally using the exact committed feature files with a mirrored Database class. The browser test now exercises keyed DOM identity, URL restoration, streaming, temporary upload consumption and failed optimistic rollback in Chromium; external database CI exercises the migration and a 270000-byte upload/consume transaction. Those tests and the full repository migration suite remain unverified until CI passes. The 12 scoped capabilities (four lifecycle phases, nested fragments, text slots, keyed reconciliation, URL state, text streams, temporary uploads, transactional consumption and optimistic text preview) are implemented, not a claim of full Laravel Livewire parity.
