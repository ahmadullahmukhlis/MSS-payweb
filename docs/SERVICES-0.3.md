# New services in 0.3.0a1

## CLI

`pyweb key:generate` creates a Fernet key only if no APP_KEY exists; new applications receive one automatically. `pyweb queue:stats` reports SQL queue states; `pyweb queue:retry ID` resets a failed job; `pyweb session:prune` deletes expired cookie sessions; `pyweb flag:set checkout on` and `pyweb flag:get checkout` manage global feature flags. Existing CLI and web starter commands remain available.

## ORM

Use SQLAlchemy typed columns and relationships with `Model`, optionally mixing in `SoftDeletes` and `Timestamps`. `Model.query(session).where_in('name', names).with_related('items').get()` supports eager loading, `count`, `exists`, `page`, `limit`, scopes (`scope_name` class method), and soft-delete filtering on facade reads. SQLAlchemy direct queries and relationship loads bypass the facade soft-delete filtering: apply explicit criteria where needed. `to_dict(include=...)` uses an optional allowlist; always use an explicit public schema for sensitive data. `Factory(Model, defaults_callable)` constructs or persists fixtures.

## Browser authentication

POST `/api/auth/session/login` with JSON email/password and optional otp; response contains a CSRF token and an HttpOnly SameSite=Strict cookie. In production the cookie is Secure. GET `/api/auth/session/me` returns the user; POST `/api/auth/session/logout` requires X-CSRF-Token. Use `Depends(auth.sessions.current)` on protected routes; all mutating requests using this dependency require the header. CSRF tokens are returned at login; no automatic refresh endpoint. Existing starter kits use bearer tokens, not cookie sessions. Local rate limiting is not sufficient for distributed deployment.

`auth.accounts.issue(user_id, 'reset-password')` and `verify-email` create single-use hashed action tokens. `reset_password` consumes tokens and revokes existing sessions/bearer tokens. `verify_email` marks the user verified. These services are not exposed as public recovery endpoints: application owners must implement verified email delivery, non-enumerating request responses, rate limits, current identity checks, and recovery policies. Never expose issued tokens in public responses/logs. TOTP enrollment is a service, not a complete UI: generate with `Accounts.new_secret()`, verify the user's password and identity before calling `enable_mfa`, then present the secret safely to an authenticator application. Enrollment revokes existing tokens, subsequent logins require an OTP, and replayed steps are rejected. Recovery codes, disable/recovery workflows, OAuth and passkeys remain pending. MFA changes and password resets require further concurrent-flow review before production.

`Encryption([current_key, old_key])` uses MultiFernet; call `rotate` to re-encrypt. `Signer` signs expiring JSON values with a separate secret at least 32 bytes long. It is not a one-time token mechanism.

## Queues

SQL job claim uses an expiring lease and ownership token. Expired running jobs can be reclaimed, and stale workers cannot overwrite a newer claim. Delivery is at least once, not exactly once. Set lease_seconds longer than the maximum job duration, use idempotency keys at the application level, and do not assume externally visible side effects are rolled back. `dispatch(..., session=transaction_session)` allows atomic enqueue with database writes. No automatic lease heartbeat or distributed scheduler yet.

## Other components

- `Flags(db)`: global, persistent boolean feature flags (not a percentage rollout or per-user system).
- `Search(Model, fields)`: case-insensitive database substring search, not full-text indexing.
- `Metrics().attach(app)`: bounded, local request count and elapsed time by route/status. Read snapshots from an authenticated admin surface if needed; no public metrics endpoint is generated.
- `RolePolicy`, `Notifications`, `AsyncEvents`, `Factory`: small explicit service APIs. No built-in RBAC persistence or durable event bus yet.
- `discover_providers(allowlist=...)`: opt-in Python package entry points in group `pyweb.providers`; only load trusted installed code. Pass the resulting providers to Application.
- `Inertia(asset_url=..., version=...)`: basic server-side page envelope, escaped HTML bootstrap, X-Inertia JSON and version mismatch response. A separate Inertia client entrypoint/assets are necessary; partial reloads, redirect semantics, shared errors and client end-to-end testing remain incomplete.
- `OpenAICompatible(base_url, api_key, model, embedding_model=...)`: optional HTTP client to a configured provider. `VectorIndex(dimensions)` and `RAG(provider,index)` support in-memory retrieval. Provider calls can send data externally and incur charges; use only trusted, authorized providers and inputs. The index is not persistent or multi-tenant. No automatic tool execution or autonomous agent runtime.
