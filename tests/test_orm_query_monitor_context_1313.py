from pyweb.database import Database
from pyweb.orm_tools import QueryMonitor
from sqlalchemy import event,text

def test_monitor_context_removes_listeners():
    db=Database("sqlite://")
    with QueryMonitor(db) as monitor:
        with monitor.capture() as profile:
            with db.transaction() as session:session.execute(text("select 1"))
        assert (profile.count, profile.failed) == (1, 0)
    for name,fn in monitor.listeners:
        assert not event.contains(db.engine,name,fn)
    monitor.close()
    db.engine.dispose()


def test_monitor_preserves_transactions_and_application_failures():
    import pytest
    from sqlalchemy.exc import DBAPIError

    db = Database('sqlite://')
    observed = []

    def record(conn, cursor, statement, parameters, context, executemany):
        observed.append(statement)

    event.listen(db.engine, 'before_cursor_execute', record)
    try:
        with QueryMonitor(db, slow_ms=0) as monitor:
            with monitor.capture() as profile:
                with db.transaction() as session:
                    assert session.execute(text('SELECT 1')).scalar_one() == 1
                with pytest.raises(DBAPIError), db.transaction() as session:
                    session.execute(text('SELECT * FROM absent_monitor_table'))
            assert (profile.count, profile.failed, profile.slow) == (2, 1, 2)
            assert observed.count('BEGIN') == 2
            with monitor.capture() as profile:
                with db.engine.connect().execution_options(pyweb_sqlite_begin_mode='IMMEDIATE') as connection:
                    assert connection.execute(text('SELECT 2')).scalar_one() == 2
            assert profile.count == 1
            assert 'BEGIN IMMEDIATE' in observed
    finally:
        event.remove(db.engine, 'before_cursor_execute', record)
        db.dispose()
