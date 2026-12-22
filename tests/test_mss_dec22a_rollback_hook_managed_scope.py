from pyweb import database_session_after_rollback as m
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
import pytest
@pytest.fixture
def session():
    engine=create_engine('sqlite://')
    try:
        with Session(engine) as s: yield s
    finally: engine.dispose()

def test_rollback_callback_inventory(session):
    assert len(m.rollback_callback_inventory([lambda:None]))==1

def test_rollback_root_transaction(session):
    assert _root(session)

def test_rollback_callback_outcomes(session):
    assert m.rollback_callback_outcomes([lambda:None])==({'index':0,'ok':True},)

def test_managed_rollback_callbacks(session):
    assert _rollback(session)['rolled_back']

def test_rollback_report(session):
    assert m.rollback_report(_rollback(session))['callbacks']==1

def test_rollback_require_callbacks(session):
    assert m.rollback_require_callbacks(_rollback(session))['failed']==()

def test_rollback_callback_failure_indices(session):
    assert m.rollback_callback_failure_indices(_rollback(session))==()

def test_rollback_retry_failed(session):
    assert m.rollback_retry_failed([lambda:None],_rollback(session),confirmed=True)==()

def test_rollback_observed_transaction(session):
    assert m.rollback_observed_transaction(session,lambda s:1,[lambda:None])['result']==1

def test_rollback_registered_callback(session):
    assert hasattr(m.rollback_registered_callback(session,lambda:None),'__enter__')

def _root(s):
    with s.begin(): return m.rollback_root_transaction(s) is s.get_transaction()
def _rollback(s):
    seen=[]
    with s.begin() as t:
        with m.managed_rollback_callbacks(s,[lambda:seen.append(1)]) as report:
            t.rollback()
    assert seen==[1]
    return report
def test_commit_not_rollback(session):
    with session.begin() as t:
        with m.managed_rollback_callbacks(session,[lambda:pytest.fail('unexpected')]) as report: t.commit()
    assert report['ended'] and not report['rolled_back']
