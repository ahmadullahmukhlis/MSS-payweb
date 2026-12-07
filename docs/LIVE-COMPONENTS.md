# Stateful reactive components (Livewire-inspired)

The new LiveComponents API is independent of the existing stateless Components API. It stores JSON state on the server in a versioned SQL row. New projects contain migration 0012 and the browser client /pyweb/live.mjs. Existing projects copy docs/upgrade/0012_live_components.py to database/migrations, run pyweb migrate, run pyweb components:live-install and mount the generated public/pyweb-live.mjs using a trusted static route (see routes/web.py in the application template).

Example in a trusted application:

```python
from pydantic import BaseModel, ConfigDict
from pyweb.live_components import LiveComponents, Transition

class State(BaseModel):
    count: int = 0
    label: str = ''

class Empty(BaseModel):
    model_config = ConfigDict(extra='forbid')

def increment(user, state, data, session):
    return Transition(State(count=state.count + 1, label=state.label), ('updated',))

live = LiveComponents(db,
    lambda user, name, action: name == 'counter' and action in ('mount', 'refresh', 'sync', 'increment'),
    lambda user: user['id'])
live.register('counter', State,
    '<p>{{ count }}</p><input data-pyweb-bind="label" data-pyweb-live value="{{ label }}"><button type="button" data-pyweb-action="increment">Increment</button>',
    lambda user: State(),
    lambda user, state: state.model_dump(),
    bindings=('label',),
    actions={'increment': (Empty, increment)},
    events=('updated',))
app.include_router(live.router(auth.current_user), prefix='/api')
```

The identity callback must return a stable, globally unique authenticated principal ID (include tenant in the identifier where necessary). The authorization callback must synchronously return exactly True for each operation. The current_user dependency must actually authenticate; with cookie authentication it MUST enforce CSRF on all unsafe methods including mount, sync and refresh. The browser accepts a bearer token provider and an optional CSRF provider. Do not allow arbitrary actions, user IDs or sensitive state from a browser. Never expose secrets in template context or persist passwords in component state. Owner identifiers are hashed for equality, not encryption or anonymization. State is ordinary database JSON, not encrypted; apply appropriate storage and access controls.

The mount callback creates initial state; each request validates permitted top-level changes and action inputs using Pydantic, obtains a conditional version update and hydrates the stored state. The synchronous action handler receives the same SQLAlchemy session as the instance transition. Return a Transition containing a state model and an optional tuple of pre-registered event names. Use the supplied session for database side effects; do not commit it independently, open competing write transactions or perform non-idempotent network calls within the action. Failed transitions roll back the version and database state. Stale requests receive 409; expired or other-user instances return 404. Use only JSON-compatible state fields and explicit schemas (for nested structures use extra=forbid). The render callback derives template variables and computed properties from the trusted state; keep mount/render side-effect-free. Jinja autoescaping is enabled; templates remain trusted code. Versions prevent duplicate successful transitions for one instance, not exactly-once external effects. No signed browser snapshots are required because state remains on the server.

Browser usage:

```javascript
import {mountLive} from '/pyweb/live.mjs';
const component = mountLive(document.querySelector('#counter'), 'counter',
    () => accessToken, {debounceMs: 300, pollMs: 5000});
await component.mount();
```

Top-level bindings use data-pyweb-bind; add data-pyweb-live for debounced synchronization, or use sync() or the next action to submit pending bindings. Checkbox values are booleans, multiple selects yield string arrays, other values are strings unless data-pyweb-json is set (then the input must contain valid JSON). Actions use data-pyweb-action on buttons or forms. Unbound named form fields become action inputs. Validation failures return 422 with known field names only, and no server error text or input values; use pyweb:live-error to show application-defined messages. Declared events dispatch pyweb:<event> DOM events after rendering; they do not contain arbitrary server payloads. During requests the component is inert and aria-busy. Polling (1–60 seconds) skips hidden tabs, active requests and pending bound edits. Unbound form values can be replaced by polling; disable polling for interactive unbound forms. The browser client restores focus and selection on matching bound fields and preserves explicitly keyed data-pyweb-preserve islands of the same tag. Use islands only for trusted local widgets without permissions-sensitive content; they do not receive server markup updates. All other content is replaced rather than fully diffed. Nested mounts are rejected. Destroy removes listeners, aborts the client request and stops polling; it does not reverse a committed server action. After an uncertain network outcome, 409 or expiry, destroy and remount deliberately; no automatic retries.

For a small file input use an action input field typed Upload. The browser sends a single base64 file per named input, maximum 256 KiB decoded, subject to the overall request body limit (default 400000 bytes). The server validates encoding and size before calling the handler. Upload.bytes() returns bytes. There is no filename, MIME trust, automatic storage, multipart streaming, temporary object store or large-upload support. Validate actual file contents and authorization before any application persistence. Do not serve uploaded bytes as executable content.

Run pyweb components:prune periodically to delete expired instances. Default sliding TTL is 1800 seconds, configurable 60–86400; the body and state limits are configurable. Rate-limit mounts, actions and polling at the edge/application, restrict database access, and enforce retention. No automatic maximum instance count or hard disk cap is included. New migrations add an independent table, no change to the legacy component protocol.

Implemented scope: mount/hydration, persisted versioned state, allowlisted binding and sync, validation, action policy, computed render context, events, polling, focused/keyed DOM preservation, bounded upload input, retention and backward-compatible scaffold/client integration. This is not full Livewire protocol compatibility; nested components, slots, general DOM morphing, streams, large temporary uploads, URL state, optimistic rendering, and advanced lifecycle hooks remain outstanding.

Five focused backend tests passed locally using a mirrored Database implementation and the exact committed new source. Node syntax checking passed. A local Chromium navigation attempt was blocked by browser administrator policy; the existing real-browser CI now includes stateful component tests. The added scaffold and full migration tests, real browser integration and external database concurrency remain unverified until CI completes.
