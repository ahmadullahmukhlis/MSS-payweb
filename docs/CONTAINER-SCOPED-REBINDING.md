# Scoped container binding replacement

Registering a new factory for a scoped service invalidates its previous cached value when each active scope next resolves that key. Re-registering the same factory is also a new binding. Nested and concurrent scopes still receive distinct instances. This addresses stale scoped instances during provider reconfiguration or controlled tests.

Existing references held by consumers cannot be revoked; rebinding is not a resource-disposal mechanism. Do not reconfigure shared production bindings per request; use a request scope or isolated child container for per-request values.
