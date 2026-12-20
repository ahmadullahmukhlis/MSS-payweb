import pytest
from pyweb.database import Database
from pyweb.auth import User,Auth
from pyweb.security import BrowserSession
from pyweb.auth_session_inventory import session_inventory as inventory,session_count
@pytest.fixture
def pair():
    db=Database('sqlite://')
    for model in (User,BrowserSession):model.__table__.create(db.engine)
    with db.transaction() as s:
        a=User.create(s,email='a@example.org',password_hash='unused').id
        b=User.create(s,email='b@example.org',password_hash='unused').id
        for i,u,t in [(1,a,10),(2,a,20),(3,b,30)]:s.add(BrowserSession(digest=str(i)*64,user_id=u,csrf='c'*64,expires=t))
    yield Auth(db),a,b
    db.engine.dispose()
def run(pair,t):return inventory(pair[0],pair[1],clock=lambda:t)

def test_contract_1(pair):
    assert run(pair,0)=={'active':2,'expired':0,'total':2}

def test_contract_2(pair):
    assert run(pair,10)=={'active':1,'expired':1,'total':2}

def test_contract_3(pair):
    assert run(pair,20)=={'active':0,'expired':2,'total':2}

def test_contract_4(pair):
    assert inventory(pair[0],pair[2],clock=lambda:10)['total']==1

def test_contract_5(pair):
    assert inventory(pair[0],999,clock=lambda:10)['total']==0

def test_contract_6(pair):
    assert session_count(pair[0],pair[1],clock=lambda:10)==1

def test_contract_7(pair):
    with pytest.raises(ValueError):inventory(pair[0],True)

def test_contract_8(pair):
    with pytest.raises(ValueError):run(pair,float('nan'))

def test_contract_9(pair):
    with pytest.raises(ValueError):run(pair,-1)

def test_contract_10(pair):
    with pytest.raises(ValueError):inventory(pair[0],pair[1],clock=None)
