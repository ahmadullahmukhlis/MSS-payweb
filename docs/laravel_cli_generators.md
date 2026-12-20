# Laravel-style CLI generators

All paths are relative to a trusted PyWeb project. New options complement the original generator commands.

| Command | Result |
|---|---|
| `pyweb make:controller ProductController --resource` | Seven resource action scaffolds |
| `pyweb make:controller ProductController --api` | Five API action scaffolds |
| `pyweb make:controller SearchController --invokable` | Callable controller |
| `pyweb make:controller ProfileController --singleton` | Show/edit/update without ID |
| `pyweb make:controller ProductController --model Product` | Scoped model dependency; model must exist |
| `pyweb make:controller ProductController --requests` | Store and update Pydantic request models |
| `pyweb make:model Product -m` | Model and reversible migration |
| `pyweb make:model Product -c` | Model and resource controller |
| `pyweb make:model Product -f` | Model factory |
| `pyweb make:model Product -s` | Model seeder |
| `pyweb make:model Product --policy` | Deny-by-default policy |
| `pyweb make:model Product --all` | All companion files, including requests and route module |
| `pyweb make:model Product -mcr` | Model, migration and resource controller |
| `pyweb make:model Product -m --api --requests --routes` | Model, migration, API controller, requests and CRUD router |

Controller scaffolds intentionally return HTTP 501 until application behavior is implemented. The opt-in model CRUD router is functional for the generated ID/name schema; it is not a generic arbitrary-schema CRUD generator. Review sample name fields, pluralization, schema, and validation before migrating. The generated migration uses existing PyWeb Migrator; `pyweb migrate` applies it. The generated policy denies every action until customized. A generated seeder inserts explicit sample rows and is not idempotent; invoke `pyweb db:seed --class ProductSeeder` deliberately.

## Route registration

New applications include routes/generated_config.py. Put explicit configuration there. Existing applications can add the following once after constructing app, db and auth, then maintain their own configuration:

```python
from pyweb.generated_routes import mount_generated_routes
mount_generated_routes(app, configurations={
    "Product": {
        "db": db, "current_user": auth.current_user,
        "scope": product_scope, "authorize": product_authorize,
    },
})
```

Implement product_scope(query, user, request) to restrict the rows visible to the principal. Implement product_authorize(user, action, resource) to return True only when authorized. For create, resource is the validated input; for view_any it is None; other actions receive a scoped model. No routes are silently enabled in existing projects. New projects automatically mount only explicitly configured generated routes. Scope is rechecked after writes; write transactions roll back on errors. PUT and PATCH both validate the sample name field. Index is capped at 100 items. Controller-only --routes registers the generated action methods, which must be implemented and authorized by the developer before use.

## File safety

Every plan is validated and compiled before writing. Existing files, traversal paths and symlink paths are rejected. Exclusive creation and cleanup protect against partial writes. Run generators in an application-owned directory; this is not protection against concurrent malicious filesystem changes.

Run targeted tests: `python -m pytest tests/test_generator_*.py -q`. CI verification is pending. These options are a Laravel-inspired subset, not a claim of exact Artisan parity.
