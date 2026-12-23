import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb import persistent_webhook_inbox as m
@pytest.fixture
def session():
    e=create_engine('sqlite://');m.InboxEvent.__table__.create(e)
    with Session(e) as s:
        with s.begin():yield s
    e.dispose()

def test_inbox_source_registry(session):
    with pytest.raises(ValueError):m.inbox_source_registry({})

def test_inbox_routed_inventory(session):
    assert len(m.inbox_routed_inventory([('a','1',{}),('a','1',{})],{'a':lambda s,p:None}))==1

def test_inbox_route_authorize(session):
    with pytest.raises(PermissionError):m.inbox_route_authorize([('a','1',{})],actor='x',authorize=lambda *a:False)

def test_inbox_route_preflight(session):
    assert m.inbox_route_preflight(session,[('a','1',{})])[0]['status']=='new'

def test_inbox_routed_batch(session):
    seen=[];h={'a':lambda s,p:seen.append(p)};r=m.inbox_routed_batch(session,[('a','1',{'x':1})],h,actor='u',authorize=lambda *a:True);assert r[0]['accepted'] and seen==[{'x':1}]

def test_inbox_routed_summary(session):
    assert m.inbox_routed_summary([{'source':'a','accepted':False}])['a']['duplicates']==1

def test_inbox_authorized_receipt(session):
    assert m.inbox_authorized_receipt(session,'a','1',actor='u',authorize=lambda *a:True) is None

def test_inbox_receipt_batch(session):
    assert m.inbox_receipt_batch(session,[('a','1')],actor='u',authorize=lambda *a:True)==(None,)

def test_inbox_require_receipts(session):
    with pytest.raises(LookupError):m.inbox_require_receipts(session,[('a','1')],actor='u',authorize=lambda *a:True)

def test_inbox_verify_receipt(session):
    assert not m.inbox_verify_receipt(None,'a','1',{})
