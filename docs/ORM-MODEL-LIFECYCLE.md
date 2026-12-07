# Model lifecycle helpers

- fill(values, allowed=...): explicit mass assignment, excluding primary keys and deleted_at.
- is_dirty(*names), is_clean(*names), dirty_values(): inspect unflushed SQLAlchemy attribute changes.
- original_values(): known prior values from attribute history; unloaded or unknown prior values may be omitted. This is not an audit log.
- refresh(session): reload an attached instance directly, discarding unflushed changes; this does not apply query scopes.
- fresh(session): scoped reload, returning the identity-mapped instance or None, not a separate copy.
- replicate(allowed=..., overrides=...): create a transient copy of explicitly selected fields, excluding identity and lifecycle timestamps.
- trashed(): detect soft-deleted models.
- first_or_new(session, match, defaults, allowed=...): return a scoped match or transient instance.
- first_or_create(session, match, defaults, allowed=...): insert if no scoped match exists.
- update_or_create(session, match, values, allowed=...): insert or modify a scoped match.

Lookup/create helpers are not atomic upserts. Define appropriate unique constraints and handle integrity errors or use the native upsert helper for concurrent writers. Scope predicates restrict lookup only, not authorization or newly inserted attributes. Callers must validate ownership and permitted fields, manage transactions and avoid exposing model internals to untrusted clients.

Run python -m pytest -q tests/test_model_lifecycle.py.
