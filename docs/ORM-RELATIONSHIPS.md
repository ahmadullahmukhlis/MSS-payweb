# Relationship queries

Declare relationships with SQLAlchemy relationship(), ForeignKey and mapped annotations. PyWeb Query now supports where_has(name,*criteria), where_doesnt_have(name,*criteria), with_scoped_related(name,*criteria), where_between and where_not_null. Collection relationships use SQL EXISTS via any(); scalar relationships use has(). For related models implementing SoftDeletes, the new relationship helpers exclude deleted rows unless include_deleted=True is explicitly set. Existing with_related and ordinary SQLAlchemy relationship loading remain unchanged.

    orders = Customer.query(session).where_has('orders', Order.status == 'paid')
    customers = orders.with_scoped_related('orders', Order.status == 'paid').get()

Apply trusted row/tenant constraints to both parent and child queries. Relationship existence conditions do not automatically restrict what is loaded; apply the appropriate loader filter separately. SQLAlchemy's identity map can retain previously loaded relationship collections; use a fresh request session for scoped reads and never treat a filtered loader as an authorization boundary. Use public resource schemas. Only direct declared relationships are supported here; nested relation paths, polymorphic helpers, relation counts, pivot mutation helpers and complete Eloquent parity remain outstanding. Tests cover scalar/collection relationships, soft deletion, constrained eager loading and invalid names.
