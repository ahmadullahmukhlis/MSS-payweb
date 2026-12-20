import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import Auth,User
from pyweb.accounts import AccountState
from pyweb.recovery import RecoveryCode,RecoveryCodes
from pyweb.auth_mfa_enrollment_status import status_router as router
@pytest.fixture
def data():
    db=Database('sqlite://')
    for model in (User,AccountState,RecoveryCode):model.__table__.create(db.engine)
    with db.transaction() as s:
        a=User.create(s,email='a@example.org',password_hash='unused').id
        b=User.create(s,email='b@example.org',password_hash='unused').id
        c=User.create(s,email='c@example.org',password_hash='unused').id
        s.add_all([AccountState(user_id=a,mfa_secret='synthetic'),AccountState(user_id=c,mfa_secret='synthetic')])
        RecoveryCodes.replace(s,a,2)
    yield Auth(db),a,b,c
    db.engine.dispose()
def run(data,uid=None,authenticated=True,**kw):
    auth,a,b,c=data;app=FastAPI();app.include_router(router(auth,**kw))
    if authenticated:app.dependency_overrides[auth.current_user]=lambda:{'id':a if uid is None else uid}
    return TestClient(app).get('/auth/mfa/status')

def test_contract_1(data):
    assert run(data).json()=={'enabled':True,'recovery_codes_remaining':2}

def test_contract_2(data):
    assert run(data,uid=data[2]).json()=={'enabled':False,'recovery_codes_remaining':0}

def test_contract_3(data):
    assert run(data,uid=data[3]).json()=={'enabled':True,'recovery_codes_remaining':0}

def test_contract_4(data):
    assert run(data,include_recovery_ready=True).json()['recovery_ready'] is True

def test_contract_5(data):
    assert run(data,uid=data[2],include_recovery_ready=True).json()['recovery_ready'] is False

def test_contract_6(data):
    assert run(data,uid=data[3],include_recovery_ready=True).json()['recovery_ready'] is False

def test_contract_7(data):
    assert run(data,authenticated=False).status_code==401

def test_contract_8(data):
    assert run(data).headers['cache-control']=='no-store'

def test_contract_9(data):
    assert run(data).headers['pragma']=='no-cache' and 'synthetic' not in run(data).text

def test_contract_10(data):
    with pytest.raises(ValueError):router(data[0],include_recovery_ready=1)
