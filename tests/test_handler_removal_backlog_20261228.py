import pytest
from types import SimpleNamespace
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb import queue_handler_registry_audit as m

def graph():
    return SimpleNamespace(handlers={"a":lambda:None,"b":lambda:None})

def test_one_shot_dependency_order():
    assert m.handler_dependency_order(graph(),{"a":iter(["b"]),"b":[]})==("b","a")
    assert m.handler_dependency_layers(graph(),{"a":iter(["b"]),"b":[]})==(("b",),("a",))

def test_report_uses_one_shot_graph():
    assert m.handler_dependency_report(graph(),{"a":iter(["missing"])})=={"handlers":1,"edges":1,"missing":{"a":("missing",)},"ready":False}

def test_require_uses_single_graph():
    assert m.handler_dependency_require(graph(),{"a":iter(["b"])})==("b","a")
    with pytest.raises(RuntimeError):m.handler_dependency_require(graph(),{"a":["a"]})

@pytest.fixture
def queue():
    db=Database("sqlite://");Job.__table__.create(db.engine);q=Queue(db)
    q.register("a",lambda _:None);q.register("b",lambda _:None)
    with db.transaction() as s:
        for name,state in (("a","pending"),("b","done"),("x","pending"),("y","pending")):s.add(Job(name=name,payload="null",available=1,state=state))
    yield q
    db.engine.dispose()

def test_removal_backlog(queue):
    assert m.handler_removal_backlog(queue,["b"])=={"a":1}
    with pytest.raises(RuntimeError):m.handler_require_removal_safe(queue,["b"])
    assert m.handler_require_removal_safe(queue,["a"])==("a",)

def test_pagination_snapshots_registry(queue):
    pages=m.audit_pages(queue,limit=1)
    assert next(pages)["items"]=={"x":1}
    queue.register("y",lambda _:None)
    assert next(pages)["items"]=={"y":1}
