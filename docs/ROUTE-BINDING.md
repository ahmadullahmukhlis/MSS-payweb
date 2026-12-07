# Route model and enum binding

Use model_binding(db, Model, parameter, current_user=..., scope=...) as a FastAPI Depends dependency. It resolves a single primary key or an explicitly named mapped column, using an authenticated user and an explicit row-filtering function. Unknown, malformed, inaccessible and ambiguous keys return 404. Soft-deleted rows are excluded by default; include_deleted=True is explicit.

    from fastapi import Depends
    from pyweb.bindings import model_binding

    product = model_binding(db, Product, 'product', current_user=auth.current_user,
        scope=lambda query, user, request: query.where('owner_id', user['id']))

    @app.get('/products/{product}')
    def show(item=Depends(product)):
        return {'id': item.id, 'name': item.name}

Use a database unique constraint for natural keys within their intended scope. Nested scoping is provided by an explicit trusted callback that reads and validates parent route parameters and filters the child query. The callback must only narrow the supplied query; the framework cannot prove that an application policy is correct. Validate route values, enforce action-specific authorization, and serialize explicit public fields rather than the raw ORM object. This uses the existing database dependency and transaction lifecycle. It does not automatically commit before sending a response, or perform implicit relationship discovery. enum_binding(MyStringEnum, 'category') binds a string-valued enum with 404 for an unknown value.

Reference: https://laravel.com/docs/13.x/routing#route-model-binding . Tests exercise authorization, custom keys, scoped children, soft deletion, ambiguity and enum resolution.