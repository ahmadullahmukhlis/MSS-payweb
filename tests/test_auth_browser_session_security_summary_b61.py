import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import Auth,User
from pyweb.accounts import AccountState
from pyweb.security import BrowserSession
from pyweb.auth_browser_session_security_summary import session_status_router as router
@pytest.fixture
def data():
    db=Database('sqlite://')
    for model in (User,AccountState,BrowserSession):model.__table__.create(db.engine)
    with db.transaction() as s:
        a=User.create(s,email='a@example.org',password_hash='unused').id
        b=User.create(s,email='b@example.org',password_hash='unused').id
        s.add(AccountState(user_id=a,verified=1,mfa_secret='synthetic'))
        for i,u,t in [(1,a,10),(2,a,20),(3,b,30)]:s.add(BrowserSession(digest=str(i)*64,user_id=u,csrf='c'*64,expires=t))
    yield Auth(db),a,b
    db.engine.dispose()
def run(data,*,uid=None,authenticated=True,**kw):
    auth,a,b=data;app=FastAPI();app.include_router(router(auth,**kw))
    if authenticated:app.dependency_overrides[auth.sessions.current]=lambda:a if uid is None else uid
    return TestClient(app).get('/auth/session/security')

def test_contract_1(data):
    assert run(data).json()=={'email_verified':True,'mfa_enabled':True}

def test_contract_2(data):
    assert run(data,uid=data[2]).json()=={'email_verified':False,'mfa_enabled':False}

def test_contract_3(data):
    assert run(data,include_session_count=True,clock=lambda:10).json()['active_sessions']==1

def test_contract_4(data):
    assert run(data,include_session_count=True,clock=lambda:20).json()['active_sessions']==0

def test_contract_5(data):
    assert run(data,uid=data[2],include_session_count=True,clock=lambda:10).json()['active_sessions']==1

def test_contract_6(data):
    assert run(data,uid=999).status_code==401

def test_contract_7(data):
    assert run(data,authenticated=False).status_code==401

def test_contract_8(data):
    assert run(data).headers['cache-control']=='no-store'

def test_contract_9(data):
    assert run(data).headers['vary']=='Cookie' and 'synthetic' not in run(data).text

def test_contract_10(data):
    with pytest.raises(ValueError):router(data[0],include_session_count=1)
