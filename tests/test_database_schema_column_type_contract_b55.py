import pytest
from sqlalchemy import text,Integer,String,Numeric,Text
from pyweb.database import Database
from pyweb.database_schema_column_type_contract import verify_column_types as check,column_type_mismatches as diff
@pytest.fixture
def db():
    d=Database('sqlite://')
    with d.engine.begin() as c:c.execute(text('CREATE TABLE a (id INTEGER, name VARCHAR(20), note TEXT)'))
    yield d;d.engine.dispose()

def test_contract_1(db):
    assert check(db,'a',{'id':Integer})=={'id':'INTEGER'}

def test_contract_2(db):
    assert check(db,'a',{'name':String})=={'name':'VARCHAR(20)'}

def test_contract_3(db):
    assert check(db,'a',{'note':(Integer,Text)})=={'note':'TEXT'}

def test_contract_4(db):
    assert diff(db,'a',{'id':String})=={'id':{'expected':['String'],'actual':'INTEGER'}}

def test_contract_5(db):
    assert diff(db,'a',{'missing':Integer})=={'missing':{'expected':['Integer'],'actual':None}}

def test_contract_6(db):
    assert diff(db,'a',{'id':(Integer,Numeric)})=={}

def test_contract_7(db):
    with pytest.raises(ValueError):check(db,'a',{'id':String})

def test_contract_8(db):
    with pytest.raises(TypeError):check(db,'a',{'id':int})

def test_contract_9(db):
    with pytest.raises(TypeError):check(db,'a',{'id':()})

def test_contract_10(db):
    with pytest.raises(ValueError):diff(db,'a',[])
