import pytest
from pyweb import queue_handler_registry_audit as m
from types import SimpleNamespace
def queue():return SimpleNamespace(handlers={"mail":lambda x:x,"report":lambda x:x})

def test_registered_names():
    assert m.registered_names(queue())==("mail","report")

def test_has_handler():
    assert m.has_handler(queue(),"mail")

def test_missing_handlers():
    assert m.missing_handlers(queue(),["mail","other"])==("other",)

def test_require_handlers():
    with pytest.raises(ValueError):
        m.require_handlers(queue(),["other"])

def test_unused_handlers():
    assert m.unused_handlers(queue(),["mail"])==("report",)

def test_registry_coverage():
    assert m.registry_coverage(queue(),["mail","other"])=={"required":2,"registered":1,"missing":1,"extra":1}

@pytest.fixture
def audit_queue():
    from pyweb.database import Database
    from pyweb.queue import Queue,Job
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    try:
        q=Queue(db)
        for name in ("mail","report"):
            q.register(name,lambda payload:None)
        with db.transaction() as s:
            for name,state in (("a","pending"),("a","waiting"),("z","running"),("mail","pending"),("ignored","done")):
                s.add(Job(name=name,state=state,payload="{}",available=100))
        yield q
    finally:db.dispose()

def test_orphan_job_count(audit_queue):
    assert m.orphan_job_count(audit_queue,limit=1)==3

def test_orphan_handler_names(audit_queue):
    assert m.orphan_handler_names(audit_queue,limit=1)==("a","z")

def test_orphan_registry_report(audit_queue):
    assert m.orphan_registry_report(audit_queue,limit=1)=={
        "registered_handlers":2,"orphan_handlers":1,"orphan_jobs":2,
        "sample":{"a":2},"limit":1,"complete":False,"next_cursor":"a",
    }
    report=m.orphan_registry_report(audit_queue)
    assert report["orphan_jobs"]==3 and report["complete"] is True

def test_registry_ready(audit_queue):
    assert not m.registry_ready(audit_queue,["mail"])
    audit_queue.register("a",lambda payload:None)
    audit_queue.register("z",lambda payload:None)
    assert m.registry_ready(audit_queue,["mail"])
    assert not m.registry_ready(audit_queue,["missing"])
