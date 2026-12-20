import pytest
from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_column_default_contract import default_mismatches as diff,verify_defaults
@pytest.fixture
def db():
    d=Database('sqlite://')
    with d.engine.begin() as c:c.execute(text('CREATE TABLE items (x INTEGER DEFAULT 7, y TEXT)'))
    yield d;d.engine.dispose()

def test_contract_1(db):
    assert verify_defaults(db,'items',{'x':'7'})=={'x':'7'}

def test_contract_2(db):
    assert verify_defaults(db,'items',{'y':None})=={'y':None}

def test_contract_3(db):
    assert diff(db,'items',{'x':'8'})['x']['actual']=='7'

def test_contract_4(db):
    assert diff(db,'items',{'z':None})['z']['missing']

def test_contract_5(db):
    assert diff(db,'items',{'x':'7'},exact=True)['y']['unexpected']

def test_contract_6(db):
    assert diff(db,'items',{'x':'7','y':None},exact=True)=={}

def test_contract_7(db):
    with pytest.raises(ValueError):verify_defaults(db,'items',{'x':'8'})

def test_contract_8(db):
    with pytest.raises(ValueError):diff(db,'items',{'x':7})

def test_contract_9(db):
    with pytest.raises(ValueError):diff(db,'items',[])

def test_contract_10(db):
    with pytest.raises(ValueError):diff(db,'items',{},exact=1)
