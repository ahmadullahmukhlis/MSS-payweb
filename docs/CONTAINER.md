# Dependency injection

Use `container.bind(Key, factory)` for transient values, `singleton=True` for application-wide values, and `scoped=True` for values shared inside one HTTP request or WebSocket connection. The application automatically establishes a scope. For a CLI job, use `with container.scope(): ...`.

Register constructor injection explicitly with `container.autowire(MyService)`. Annotated dependencies must already be bound, and unbound optional arguments use their defaults. Factories are synchronous; automatic resource disposal and asynchronous factories are not provided. Use explicit context managers for resources. Register bindings at startup, not during request handling. Detached background jobs must establish their own scope and must not retain request-local state. Circular dependencies and singleton capture of scoped values are rejected.
