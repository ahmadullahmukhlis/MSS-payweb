import pytest
from argon2 import PasswordHasher
from pyweb.database import Database
from pyweb.auth import User
from pyweb.auth_password_rehash_workflow import upgrade_hash as upgrade
@pytest.fixture
def data():
    db=Database('sqlite://');User.__table__.create(db.engine)
    old=PasswordHasher(time_cost=1,memory_cost=1024,parallelism=1)
    new=PasswordHasher(time_cost=2,memory_cost=1024,parallelism=1)
    with db.transaction() as s:
        row=User.create(s,email='a@example.org',password_hash=old.hash('password'))
        yield s,row,new
    db.engine.dispose()

def test_contract_1(data):
    s,r,h=data;assert upgrade(s,r.id,'password',h);s.refresh(r);assert not h.check_needs_rehash(r.password_hash)

def test_contract_2(data):
    s,r,h=data;old=r.password_hash;assert not upgrade(s,r.id,'wrong',h) and r.password_hash==old

def test_contract_3(data):
    s,r,h=data;assert upgrade(s,r.id,'password',h);s.refresh(r);old=r.password_hash;assert upgrade(s,r.id,'password',h) and r.password_hash==old

def test_contract_4(data):
    s,r,h=data;assert not upgrade(s,999,'password',h)

def test_contract_5(data):
    s,r,h=data;r.password_hash='bad';assert not upgrade(s,r.id,'password',h)

def test_contract_6(data):
    s,r,h=data
    with pytest.raises(ValueError):upgrade(s,True,'password',h)

def test_contract_7(data):
    s,r,h=data
    with pytest.raises(ValueError):upgrade(s,r.id,'éé',h,max_password_bytes=3)

def test_contract_8(data):
    s,r,h=data;assert upgrade(s,r.id,'password',h,max_password_bytes=8)

def test_contract_9(data):
    s,r,h=data
    with pytest.raises(ValueError):upgrade(s,r.id,'password',h,max_password_bytes=True)

def test_contract_10(data):
    s,r,h=data
    with pytest.raises(ValueError):upgrade(s,r.id,chr(0xd800),h)
