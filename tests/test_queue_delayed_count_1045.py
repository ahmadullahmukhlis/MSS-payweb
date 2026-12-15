from pyweb.database import Database
from pyweb.queue import Queue,Job

def test_delayed_count(monkeypatch):
    clock=[100]
    monkeypatch.setattr("pyweb.queue.time.time",lambda:clock[0])
    db=Database("sqlite:///:memory:")
    Job.__table__.create(db.engine)
    q=Queue(db);q.register("work",lambda p:None)
    q.dispatch("work")
    q.dispatch("work",delay=20)
    q.cancel(q.dispatch("work",delay=30))
    assert q.delayed_count(name="work")==1
    clock[0]=120
    assert q.delayed_count()==0
    assert q.ready_count()==2
    db.engine.dispose()
