import pytest
from sqlalchemy import text
from itertools import repeat
from pyweb.database import Database
from pyweb.database_index_column_order_audit import missing_indexes as missing
@pytest.fixture
def db():
    d=Database('sqlite://')
    with d.engine.begin() as c:
        c.execute(text('CREATE TABLE items (x INTEGER,y INTEGER)'))
        c.execute(text('CREATE INDEX ix_xy ON items (x,y)'))
        c.execute(text('CREATE UNIQUE INDEX ix_y ON items (y)'))
    yield d;d.engine.dispose()

def test_contract_1(db):
    assert missing(db,'items',[['x','y']])==[]

def test_contract_2(db):
    assert missing(db,'items',[['y','x']])==[('y','x')]

def test_contract_3(db):
    assert missing(db,'items',[['y']],unique_only=True)==[]

def test_contract_4(db):
    assert missing(db,'items',[['x','y']],unique_only=True)==[('x','y')]

def test_contract_5(db):
    assert missing(db,'items',[])==[]

def test_contract_6(db):
    with pytest.raises(ValueError):missing(db,'items',[['x','x']])

def test_contract_7(db):
    with pytest.raises(ValueError):missing(db,'items',['xy'])

def test_contract_8(db):
    with pytest.raises(ValueError):missing(db,'items',[[]])

def test_contract_9(db):
    with pytest.raises(ValueError):missing(db,'items',repeat(['x']))

def test_contract_10(db):
    with pytest.raises(ValueError):missing(db,'items',[],unique_only=1)
