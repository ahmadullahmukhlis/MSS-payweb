import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import Auth,User
from pyweb.social import SocialIdentity
from pyweb.auth_social_linked_identities_list import identities_router as router
@pytest.fixture
def data():
    db=Database('sqlite://')
    for model in (User,SocialIdentity):model.__table__.create(db.engine)
    with db.transaction() as s:
        a=User.create(s,email='a@example.org',password_hash='unused').id
        b=User.create(s,email='b@example.org',password_hash='unused').id
        c=User.create(s,email='c@example.org',password_hash='unused').id
        for p,u in [('google',a),('github',a),('other',b)]:s.add(SocialIdentity(provider=p,subject='synthetic-'+p,user_id=u))
    yield Auth(db),a,b,c
    db.engine.dispose()
def run(data,uid=None,authenticated=True,**kw):
    auth,a,b,c=data
    app=FastAPI();app.include_router(router(auth,**kw))
    if authenticated:app.dependency_overrides[auth.current_user]=lambda:{'id':a if uid is None else uid}
    return TestClient(app).get('/auth/social/identities')

def test_contract_1(data):
    assert run(data).json()=={'providers':['github','google']}

def test_contract_2(data):
    assert run(data,uid=data[2]).json()=={'providers':['other']}

def test_contract_3(data):
    assert run(data,uid=data[3]).json()=={'providers':[]}

def test_contract_4(data):
    assert run(data,include_count=True).json()['count']==2

def test_contract_5(data):
    assert run(data,uid=data[3],include_count=True).json()['count']==0

def test_contract_6(data):
    assert run(data,authenticated=False).status_code==401

def test_contract_7(data):
    assert run(data).headers['cache-control']=='no-store'

def test_contract_8(data):
    assert run(data).headers['pragma']=='no-cache'

def test_contract_9(data):
    assert {v.strip().lower() for v in run(data).headers['vary'].split(',')}=={'authorization','cookie'} and 'synthetic' not in run(data).text

def test_contract_10(data):
    with pytest.raises(ValueError):router(data[0],include_count=1)
