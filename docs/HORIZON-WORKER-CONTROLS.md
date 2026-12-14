# Fleet controls

Mount controls_router with authenticated operator dependency and per-worker policy. Explicitly select up to 100 active worker IDs; all are checked before a transactional desired-state update. A pause takes effect at the next cooperative worker boundary and does not kill running jobs. Never expose operations to normal users. If using browser authentication, enforce CSRF. PostgreSQL/MySQL provide row locks; SQLite has different concurrency semantics.
