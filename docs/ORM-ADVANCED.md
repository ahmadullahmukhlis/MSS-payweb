# Advanced ORM relationships

The existing Query and SQLAlchemy model declarations remain compatible. No framework schema migration is necessary. Applications must declare their own tables, relationships and foreign-key constraints.

## Nested existence and eager loading

    orders = Customer.query(session).where_has('orders.items', Item.quantity > 0)
    missing = Customer.query(session).where_doesnt_have('orders.items')
    customers = orders.with_scoped_related('orders.items', Item.quantity > 0).get()

A path may contain up to eight declared scalar or collection relationships. Each hop uses the mapped relationship and excludes SoftDeletes targets by default, including intermediate targets. include_deleted=True opts into deleted related rows on all hops. Additional SQL criteria apply to the final relationship only; use trusted expressions referring to that target. These are three separate capabilities: nested existence, nested absence and nested constrained eager loading. Existence filtering does not constrain every loaded collection; use the appropriate eager loader independently. The SQLAlchemy identity map can retain already loaded collections. Use fresh request-scoped sessions and independent tenant/authorization policies; a loader is not an access-control boundary.

## Related aggregates and count filters

    from pyweb.relation_stats import RelationStat
    query = Customer.query(session).where_related_count('orders', '>=', 2)
    rows = query.relation_stats(
        order_count=RelationStat('orders'),
        total=RelationStat('orders','sum','amount'),
        average=RelationStat('orders','avg','amount'),
        minimum=RelationStat('orders','min','amount'),
        maximum=RelationStat('orders','max','amount'),
    )
    for customer, stats in rows:
        print(customer.id, stats['total'])

where_related_count supports =, !=, >, >=, <, <= and nonnegative integer thresholds. relation_stats returns (model, dictionary) pairs, with up to sixteen named projections; it does not mutate ORM instances or add persistence columns. Related count, sum, average, minimum and maximum use correlated SQL aggregate subqueries over the declared direct relationship. Existing parent filters, limits and ordering are retained. Count returns zero when no related rows match, other aggregates follow SQL NULL semantics; AVG representation is driver-specific. Sum and average require mapped numeric columns. Collection, scalar and plain many-to-many mappings are supported, with soft-deleted targets excluded unless explicitly included. Aggregates count joined rows, not DISTINCT values. For conditional aggregation, pass predicate=lambda related: related.status == 'paid'; use the provided SQL alias, not the original model. The callback is synchronous, trusted code and must return a SQL expression. Aggregate names and relationship/column choices should come from application allowlists, not raw user input. Nested aggregate paths, polymorphic query helpers and automatic global tenant scopes are not included.

## Pivot operations

    from pyweb.pivot import attach, detach, sync
    attach(session, customer, 'tags', tag_a, tag_b)
    detach(session, customer, 'tags', tag_a)
    sync(session, customer, 'tags', [tag_b, tag_c])

These helpers operate on a declared non-view-only many-to-many relationship whose secondary table has exactly two primary-key columns with simple equality joins to single-column model primary keys. Custom association models, extra pivot attributes and custom joins are not supported. Pass existing persistent model objects from the same session, after authorizing the parent and every target. Attach is idempotent, detach only removes listed associations, and sync replaces the entire association set (including hidden/soft-deleted associations not in the desired list). Do not use sync to update a partially authorized set. Empty sync removes all associations. A maximum of 500 supplied target objects is accepted per call; existing rows are read to compute changes. Soft-deleted targets cannot be newly attached; they can be detached using explicitly loaded objects.

The helpers perform SQL insert/delete in the caller's transaction, flush outstanding changes first, and expire all loaded ORM state after the write so both sides of previously loaded relationships refresh. They do not commit or invoke association-model observers. Return values are attached/detached counts. Server databases use a parent row lock to serialize cooperating writers using the same parent mapping; SQLite has no equivalent row lock. Use one canonical mutation direction, handle transient database conflicts by retrying the whole transaction, and avoid claiming serialization with arbitrary writers or reverse-direction mutations. Unique keys and foreign keys must be enforced by the database. Verify real concurrent behavior before production use.

## Verification and scope

Six new SQLite tests and four existing relationship regression tests passed locally on the mirrored database source, including rollback, identity-map refresh, cross-session rejection, target limits, nested soft-delete behavior and aggregates. PostgreSQL/MySQL SQL compilation passed; real server execution is added to the existing external database CI matrix using disposable empty databases only. Full repository CI and external concurrency tests remain acceptance gates. The twelve scoped capabilities are implemented; this is not full Laravel Eloquent parity. Polymorphic relations, association objects with extra fields, global scopes, replication and additional database query methods remain separate work.
