import pytest
from sqlalchemy import text
from itertools import repeat
from pyweb.database import Database
from pyweb.database_schema_required_tables import SchemaContract
@pytest.fixture
def db():
    d=Database('sqlite://')
    with d.engine.begin() as c:
        c.execute(text('CREATE TABLE accounts (id INTEGER, name TEXT)'))
        c.execute(text('CREATE VIEW report AS SELECT id FROM accounts'))
    yield d;d.engine.dispose()

def test_present(db):
    assert SchemaContract({'accounts':['id']}).check(db)=={}

def test_missing_table(db):
    assert SchemaContract({'absent':[]}).check(db)=={'absent':{'missing_table':True}}

def test_missing_columns(db):
    assert SchemaContract({'accounts':['z','a']}).check(db)=={'accounts':{'missing_columns':['a','z']}}

def test_view_denied(db):
    assert SchemaContract({'report':['id']}).check(db)=={'report':{'missing_table':True}}

def test_view_allowed(db):
    assert SchemaContract({'report':['id']},allow_views=True).check(db)=={}

def test_require(db):
    with pytest.raises(RuntimeError):SchemaContract({'absent':[]}).require(db)

def test_snapshot(db):
    cols=['id'];c=SchemaContract({'accounts':cols});cols.append('x');assert c.check(db)=={}

def test_scalar(db):
    with pytest.raises(ValueError):SchemaContract({'accounts':'id'})

def test_infinite(db):
    with pytest.raises(ValueError):SchemaContract({'accounts':repeat('id')})

def test_invalid_flag(db):
    with pytest.raises(ValueError):SchemaContract({},allow_views=1)
