from pyweb import queue_handler_registry_audit as m
from types import SimpleNamespace
import pytest
q=SimpleNamespace(handlers={'a':lambda:None,'b':lambda:None})

def test_handler_count():
    assert m.handler_count(q)==2

def test_handlers_present():
    assert m.handlers_present(q,['a','c'])==('a',)

def test_handlers_all():
    assert m.handlers_all(q,['a','b'])

def test_handlers_any():
    assert m.handlers_any(q,['a','x'])

def test_handler_prefix():
    assert m.handler_prefix(q,'a')==('a',)

def test_handler_coverage_ratio():
    assert m.handler_coverage_ratio(q,['a','c'])==0.5

def test_handler_inventory_diff():
    assert m.handler_inventory_diff(['a','c'],['a','b'])=={'added':('b',),'removed':('c',),'retained':('a',)}

def test_handler_contract_report():
    assert m.handler_contract_report(q,['a','c'])['missing_names']==('c',)

def test_handler_require_exact():
    assert m.handler_require_exact(q,['b','a'])==('a','b')

def test_audit_pages():
    from pyweb.database import Database
    from pyweb.queue import Queue,Job
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    try:
        queue=Queue(db)
        queue.register("a",lambda payload:None)
        with db.transaction() as session:
            for name,state in (("x","pending"),("y","pending"),("y","waiting"),("a","pending"),("ignored","done")):
                session.add(Job(name=name,state=state,payload="{}",available=100))
        assert list(m.audit_pages(queue,limit=1))==[
            {"items":{"x":1},"next_cursor":"x"},
            {"items":{"y":2},"next_cursor":None},
        ]
        assert list(m.audit_pages(queue,limit=1,states=["waiting"]))==[
            {"items":{"y":1},"next_cursor":None}
        ]
        with pytest.raises(RuntimeError,match="page budget"):
            list(m.audit_pages(queue,limit=1,max_pages=1))
    finally:db.dispose()
