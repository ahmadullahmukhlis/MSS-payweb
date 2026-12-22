from pyweb import queue_handler_registry_audit as m
from types import SimpleNamespace
q=SimpleNamespace(handlers={'a':lambda:None,'b':lambda:None})
import pytest
@pytest.fixture(autouse=True)
def empty_audit(monkeypatch):
    monkeypatch.setattr(m,'audit_pages',lambda *args,**kwargs:iter([{'items':{},'next_cursor':None}]))

def test_handler_registry_digest():
    assert m.handler_registry_digest(['a','b'])==m.handler_registry_digest(['b','a'])

def test_handler_registry_verify():
    assert m.handler_registry_verify(q,m.handler_registry_digest(['a','b']))==('a','b')

def test_handler_registry_manifest():
    assert m.handler_registry_manifest(q)['handlers']==('a','b')

def test_handler_manifest_validate():
    assert m.handler_manifest_validate(m.handler_registry_manifest(q))==('a','b')

def test_handler_manifest_compare():
    assert m.handler_manifest_compare(q,m.handler_registry_manifest(q))['added']==()

def test_handler_registry_require_retained():
    assert m.handler_registry_require_retained(q,m.handler_registry_manifest(q))==('a','b')

def test_handler_orphan_inventory():
    assert m.handler_orphan_inventory(q,max_pages=1)=={}

def test_handler_removal_plan():
    assert m.handler_removal_plan(q,['a'])['removed']==('b',)

def test_handler_registry_release_report():
    assert m.handler_registry_release_report(q,m.handler_registry_manifest(q))['ready']

def test_handler_registry_release_gate():
    assert m.handler_registry_release_gate(q,m.handler_registry_manifest(q))['ready']
