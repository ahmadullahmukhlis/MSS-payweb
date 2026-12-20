import pytest
from pyweb.database import Database
from pyweb.auth import User,Token
from pyweb.auth_expired_token_pruning import prune_tokens
@pytest.fixture
def pair():
    db=Database('sqlite://')
    for model in (User,Token):model.__table__.create(db.engine)
    with db.transaction() as s:
        a=User.create(s,email='a@example.org',password_hash='unused').id
        b=User.create(s,email='b@example.org',password_hash='unused').id
        for k,u,t in [('a',a,10),('b',a,20),('c',b,10)]:s.add(Token(digest=k*64,user_id=u,expires=t))
    yield db,a,b
    db.engine.dispose()
def run(pair,**kw):return prune_tokens(pair[0],clock=lambda:10,**kw)

def test_contract_1(pair):
    assert run(pair)==2

def test_contract_2(pair):
    assert run(pair,limit=1)==1 and run(pair)==1

def test_contract_3(pair):
    assert run(pair,dry_run=True)==2 and run(pair)==2

def test_contract_4(pair):
    assert run(pair,user_id=pair[1])==1 and run(pair)==1

def test_contract_5(pair):
    assert run(pair,user_id=999)==0

def test_contract_6(pair):
    assert run(pair)==2 and run(pair)==0

def test_contract_7(pair):
    with pytest.raises(ValueError):run(pair,user_id=True)

def test_contract_8(pair):
    with pytest.raises(ValueError):run(pair,dry_run=1)

def test_contract_9(pair):
    with pytest.raises(ValueError):prune_tokens(pair[0],clock=lambda:float('inf'))

def test_contract_10(pair):
    with pytest.raises(ValueError):run(pair,limit=5001)
