import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import Auth,User
from pyweb.accounts import AccountState
from pyweb.social import SocialIdentity
from pyweb.auth_account_security_summary import security_summary_router as router
@pytest.fixture
def data():
    db=Database('sqlite://')
    for model in (User,AccountState,SocialIdentity):model.__table__.create(db.engine)
    with db.transaction() as s:
        a=User.create(s,email='a@example.org',password_hash='unused').id
        b=User.create(s,email='b@example.org',password_hash='unused').id
        s.add(AccountState(user_id=a,verified=1,mfa_secret='synthetic'))
        for p,u in [('github',a),('google',a),('other',b)]:s.add(SocialIdentity(provider=p,subject='synthetic-'+p,user_id=u))
    yield Auth(db),a,b
    db.engine.dispose()
def run(data,*,other=False,authenticated=True,**kw):
    auth,a,b=data
    app=FastAPI();app.include_router(router(auth,**kw))
    if authenticated:app.dependency_overrides[auth.current_user]=lambda:{'id':b if other else a}
    return TestClient(app).get('/auth/security/summary')

def test_contract_1(data):
    assert run(data).json()=={'email_verified':True,'mfa_enabled':True,'social_providers':['github','google']}

def test_contract_2(data):
    assert run(data,other=True).json()=={'email_verified':False,'mfa_enabled':False,'social_providers':['other']}

def test_contract_3(data):
    assert run(data,include_provider_count=True).json()['social_provider_count']==2

def test_contract_4(data):
    assert run(data,other=True,include_provider_count=True).json()['social_provider_count']==1

def test_contract_5(data):
    assert 'social_provider_count' not in run(data).json()

def test_contract_6(data):
    assert run(data,authenticated=False).status_code==401

def test_contract_7(data):
    assert run(data).headers['cache-control']=='no-store'

def test_contract_8(data):
    assert run(data).headers['pragma']=='no-cache'

def test_contract_9(data):
    assert {v.strip().lower() for v in run(data).headers['vary'].split(',')}=={'authorization','cookie'} and 'synthetic' not in run(data).text

def test_contract_10(data):
    with pytest.raises(ValueError):router(data[0],include_provider_count=1)
