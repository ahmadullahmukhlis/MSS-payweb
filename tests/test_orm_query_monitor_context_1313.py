from pyweb.database import Database
from pyweb.orm_tools import QueryMonitor
from sqlalchemy import event,text

def test_monitor_context_removes_listeners():
    db=Database("sqlite://")
    with QueryMonitor(db) as monitor:
        with monitor.capture() as profile:
            with db.transaction() as session:session.execute(text("select 1"))
        assert profile.count>=1
    for name,fn in monitor.listeners:
        assert not event.contains(db.engine,name,fn)
    monitor.close()
    db.engine.dispose()
