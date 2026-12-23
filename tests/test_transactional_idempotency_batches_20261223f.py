import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb import persistent_idempotency_records as m
FP='a'*64
@pytest.fixture
def session():
    e=create_engine('sqlite://')
    m.IdempotencyRecord.__table__.create(e)
    with Session(e) as s:
        with s.begin():yield s
    e.dispose()

def test_record_batch_inventory(session):
    with pytest.raises(ValueError):m.record_batch_inventory([('u','k',FP),('u','k',FP)])

def test_record_inspect(session):
    assert m.record_inspect(session,'u','k',FP)=='missing'

def test_record_batch_status(session):
    assert list(m.record_batch_status(session,[('u','k',FP)]).values())==['missing']

def test_record_batch_preflight(session):
    assert m.record_batch_preflight(session,[('u','k',FP)])==(('u','k',FP),)

def test_record_clean_transaction(session):
    assert m.record_clean_transaction(session) is session

def test_execute_batch_atomic(session):
    rows=m.execute_batch_atomic(session,[('u','k',FP)],lambda s,p,k:{'ok':True});assert not rows[0]['replayed']
    rows=m.execute_batch_atomic(session,[('u','k',FP)],lambda *a:pytest.fail('replayed'));assert rows[0]['replayed']

def test_execute_batch_authorized(session):
    with pytest.raises(PermissionError):m.execute_batch_authorized(session,[('u','k',FP)],lambda *a:1,actor='x',authorize=lambda *a:False)

def test_record_batch_replay(session):
    with pytest.raises(LookupError):m.record_batch_replay(session,[('u','k',FP)])

def test_record_batch_summary(session):
    assert m.record_batch_summary([{'replayed':True},{'replayed':False}])['executed']==1

def test_record_batch_require_replayed(session):
    with pytest.raises(RuntimeError):m.record_batch_require_replayed([{'replayed':False,'result':1}])
