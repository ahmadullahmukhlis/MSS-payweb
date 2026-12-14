"""Bounded transactional dispatch of authoritative Scout synchronization jobs."""
from .scout_sync import SearchSync

def enqueue_batch(sync, session, identities):
    """Validate all identities before dispatch; commit with the caller's write."""
    if not isinstance(sync, SearchSync):
        raise TypeError("SearchSync service required")
    if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=500:
        raise ValueError("Expected 1 to 500 record identities")
    validated=[sync._identity(identity) for identity in identities]
    if len(set(validated))!=len(validated):
        raise ValueError("Duplicate identities")
    if not session.in_transaction() or session.get_bind() is not sync.queue.db.engine:
        raise ValueError("Use the business database transaction")
    # pysqlite legacy transaction control may not issue BEGIN for a logical
    # SQLAlchemy transaction until the first write. A standalone SAVEPOINT
    # would then commit its changes on RELEASE, even if the caller rolls back.
    connection=session.connection()
    if connection.dialect.name=="sqlite":
        driver=connection.connection.driver_connection
        if getattr(driver,"in_transaction",None) is False:
            connection.exec_driver_sql("BEGIN")
    # A savepoint prevents a caught dispatch error from committing a partial batch.
    with session.begin_nested():
        return [sync.enqueue(session, identity) for identity in validated]
