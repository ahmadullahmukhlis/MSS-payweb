import pytest
from sqlalchemy import Table,Column,MetaData,Numeric,String
from pyweb.database import Database
from pyweb.database_migration_numeric_precision_contract import verify_precision as check
@pytest.fixture
def db():
    d=Database('sqlite://');m=MetaData()
    Table('items',m,Column('amount',Numeric(12,4)),Column('name',String(20)))
    m.create_all(d.engine);yield d;d.engine.dispose()

def test_contract_1(db):
    assert check(db,'items',{'amount':(12,4)})=={'amount':(12,4)}

def test_contract_2(db):
    with pytest.raises(ValueError):check(db,'items',{'amount':(10,2)})

def test_contract_3(db):
    assert check(db,'items',{'amount':(10,2)},minimum=True)=={'amount':(12,4)}

def test_contract_4(db):
    with pytest.raises(ValueError):check(db,'items',{'amount':(12,2)},minimum=True)

def test_contract_5(db):
    with pytest.raises(ValueError):check(db,'items',{'amount':(12,5)},minimum=True)

def test_contract_6(db):
    with pytest.raises(ValueError):check(db,'items',{'name':(12,4)})

def test_contract_7(db):
    with pytest.raises(ValueError):check(db,'items',{'missing':(12,4)})

def test_contract_8(db):
    with pytest.raises(ValueError):check(db,'items',{'amount':(True,0)})

def test_contract_9(db):
    with pytest.raises(ValueError):check(db,'items',{'amount':(2,3)})

def test_contract_10(db):
    with pytest.raises(ValueError):check(db,'items',{'amount':(1,)})
