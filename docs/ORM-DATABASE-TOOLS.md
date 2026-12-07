# ORM database tools

These opt-in extensions require no new framework migration. Define application-specific schemas and constraints in your own migrations.

## Global and local query scopes

    class Order(Model):
        # ... existing mapped columns ...
        __query_scopes__ = (lambda model, session: model.tenant_id == session.info['tenant_id'],)

        @classmethod
        def scope_paid(cls, query):
            return query.where('status', 'paid')

    orders = Order.query(session).scope('paid').get()

Configure trusted session information from the authenticated request, never from unverified input. A tuple of at most 16 synchronous scope callbacks produces SQL predicates on every Query terminal read via _select, including Model.find, count, relationship-stat parent selection, pluck and keyset iteration. with_trashed only removes the built-in soft-deletion condition. Missing context and invalid callbacks fail rather than returning an unscoped query. Named local scopes must return a Query for the same model and session. They are trusted query-building functions, not arbitrary user-callable method names.

These scopes apply to the root PyWeb Query only. They do not automatically constrain related targets, relationship aggregates, eager/lazy relationship loads, raw SQLAlchemy statements, writes, or previously loaded identity-map objects. Explicitly scope every relationship and authorize every mutation. Do not treat the mechanism as row-level security. Use one request-scoped session per principal.

## Polymorphic relations

    from pyweb.orm_tools import MorphMap
    morph = MorphMap({'order': Order, 'customer': Customer})
    morph.associate(session, note, order, type_field='kind',
        id_field='target_id', authorize=can_associate)
    target = morph.resolve(session, note, type_field='kind',
        id_field='target_id', authorize=can_read)

Declare ordinary string discriminator and integer ID columns on the source model. Aliases map to explicit registered model classes with single integer primary keys; no dynamic imports. Association requires active persistent objects in the same session and an explicit policy returning True. Resolution honors target root Query scopes and soft deletion, then invokes the explicit policy; unknown, missing or denied targets return None. Association and resolution policies must independently authorize source and target. Generic foreign keys cannot enforce cross-table referential integrity; applications own deletion/orphan policy and target existence at commit. This is not automatic polymorphic eager loading or morph-to-many support.

## Attribute-bearing pivot records and exists projections

    from pyweb.pivot import set_attributes
    created = set_attributes(session, account, 'groups', group,
                             {'level': 3}, allowed=('level',))
    from pyweb.relation_stats import RelationStat
    result = Account.query(session).relation_stats(
        has_group=RelationStat('groups','exists'))

The new pivot helper inserts or updates one association row in the current transaction. It requires a simple secondary table, a two-column primary key consisting exactly of the relationship join columns, single-column parent/target primary keys and simple equality joins. Extra pivot columns are explicitly allowlisted; join keys cannot be changed. Database constraints and application validation still apply. A new row must supply all required extra values or have defaults. The existing attach/detach/sync helpers retain their two-column-table restriction. No association-object lifecycle observers run for these raw association writes. Parent-row locking serializes cooperating writers on supported server databases, not all writers or SQLite. Expiration refreshes loaded state after writes. Use explicit authorization for both sides.

RelationStat('relationship','exists') returns a boolean SQL EXISTS projection rather than a count. Predicate and include_deleted retain the existing related aggregate semantics. Root scopes are independent of related-target filtering.

## Transactions and bulk upserts

    from pyweb.orm_tools import savepoint, upsert
    with db.transaction() as session:
        with savepoint(session):
            # transactional work
            pass
        upsert(session, Product, [
            {'id': 1, 'name': 'Product A'},
            {'id': 2, 'name': 'Product B'},
        ], update_fields=('name',))

The savepoint wrapper ensures a real SQLite outer transaction before using SQLAlchemy begin_nested, so releasing an initial savepoint cannot accidentally commit the outer transaction. Pending ORM changes may be flushed when beginning a nested transaction; flush or isolate changes deliberately. A failed nested operation rolls back its savepoint, while an outer rollback still rolls back successful nested operations.

Native upsert supports 1–500 uniform dictionaries, explicit non-null primary keys, and explicit non-key update columns. It rejects duplicate keys in one batch. SQLite and PostgreSQL target the primary key; MySQL/MariaDB use ON DUPLICATE KEY UPDATE only when mapped and reflected schema contain no additional unique keys. Do not alter schema concurrently with upserts. Use trusted, validated data and explicit authorization: bulk operations bypass root scopes, casts, mass-assignment allowlists, model observers and normal per-instance update hooks. They do not automatically restore soft-deleted rows. Returned count is input rows, not affected-row count. No commit is performed; failures must roll back the transaction. Respect driver bind-variable and packet limits, using smaller batches for wide tables.

## Chunk processing, lazy iteration and query helpers

    for batch in Order.query(session).chunks(100):
        process(batch)
    for order in Order.query(session).lazy(100):
        process_one(order)
    ids = Order.query(session).where_any(Order.status=='paid',
        Order.status=='settled').pluck('id')

Chunks and lazy iterate simple model queries in ascending single-integer-PK order, overriding previous ordering, preserving root filters and soft-delete scopes. An initial high-water mark bounds the scan; limit and offset are rejected. This is keyset iteration, not an immutable snapshot or guarantee against concurrent changes. Do not mutate primary keys or rely on arbitrary joined/grouped SQL statements. Keep the session open and avoid retaining all objects if memory is a concern; related collections and dirty objects can still consume memory. Batch size is 1–1000. where_any groups trusted SQL predicates with OR while preserving existing AND filters. pluck selects a mapped column and returns a materialized list; use explicit bounds when appropriate.

## Explicit read/write routing

    from pyweb.orm_tools import ReadRouting
    router = ReadRouting(primary_db, [replica_db])
    with router.read(replica=0) as session:
        rows = Order.query(session).limit(10).get()
    with router.write() as session:
        # primary transaction
        pass
    with router.read(consistent=True) as session:
        # explicit primary read after a write
        pass

Read sessions use the selected configured replica; without replicas or with consistent=True they use the primary. All writes go to the primary. Read sessions reject ORM flushes and ordinary non-SELECT session execution and roll back on exit. They are not database-enforced read-only transactions: trusted raw connections, SQL functions and other escape hatches can bypass these safeguards. Configure actual database permissions and read-only replica credentials. Return serialized data from inside the session; rollback/close can expire ORM objects. Replication setup, lag tracking, automatic failover, health checks and read-your-writes stickiness are not provided. This is explicit routing for preconfigured replicas, not a replication engine.

## Query monitoring

    from pyweb.orm_tools import QueryMonitor
    monitor = QueryMonitor(db, slow_ms=100)
    try:
        with monitor.capture() as profile:
            with db.transaction() as session:
                rows = Order.query(session).limit(10).get()
        print(profile.count, profile.failed, profile.total_ms, profile.slow)
    finally:
        monitor.close()

Install one monitor per desired engine at application startup and close after captured work has stopped. Synchronous context-local captures count completed cursor executions including failed executions with a cursor context, total elapsed cursor time and executions at or above the threshold. Nested captures are independent, not inclusive. Executemany counts as one call. No SQL text, bindings or exception contents are stored. Use bounded synchronous work; sharing a captured profile across concurrent threads or detached tasks is not supported. Persistent request diagnostics remain available separately.

## Verification

Eight new ORM tests and ten existing relationship regressions passed locally (18 total), using SQLite with the exact committed implementation files and a minimal package initializer. The existing external database CI now also runs the new test module against disposable PostgreSQL and MySQL databases. Production replica provisioning, real cross-database execution, concurrency stress and the full framework test suite remain acceptance gates. The twelve requested scoped features are implemented, but complete Eloquent parity is not claimed.
