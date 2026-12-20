import pytest
from itertools import repeat
from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_check_constraint_inventory import check_inventory,require_checks
@pytest.fixture
def db():
    d=Database('sqlite://')
    with d.engine.begin() as c:c.execute(text('CREATE TABLE items (x INTEGER, CONSTRAINT positive CHECK (x>0), CONSTRAINT small CHECK (x<100))'))
    yield d;d.engine.dispose()

def test_contract_1(db):
    assert require_checks(db,'items',['positive'])

def test_contract_2(db):
    assert require_checks(db,'items',['small','positive'],exact=True)

def test_contract_3(db):
    with pytest.raises(ValueError):require_checks(db,'items',['positive'],exact=True)

def test_contract_4(db):
    with pytest.raises(ValueError):require_checks(db,'items',['missing'])

def test_contract_5(db):
    assert [x['name'] for x in check_inventory(db,'items')]==['positive','small']

def test_contract_6(db):
    assert require_checks(db,'items',['positive','positive'])

def test_contract_7(db):
    with pytest.raises(ValueError):require_checks(db,'items','positive')

def test_contract_8(db):
    with pytest.raises(ValueError):require_checks(db,'items',repeat('positive'))

def test_contract_9(db):
    with pytest.raises(ValueError):require_checks(db,'items',[],exact=1)

def test_contract_10(db):
    with pytest.raises(ValueError):check_inventory(db,'')
