import pytest
from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_schema_nullability_audit import nullability_mismatches as audit
@pytest.fixture
def db():
    d=Database('sqlite://')
    with d.engine.begin() as c:c.execute(text('CREATE TABLE items (name TEXT NOT NULL, alias TEXT)'))
    yield d;d.engine.dispose()

def test_match(db):
    assert audit(db,'items',{'name':False,'alias':True})=={}

def test_mismatch(db):
    assert audit(db,'items',{'alias':False})=={'alias':{'expected':False,'actual':True}}

def test_missing(db):
    assert audit(db,'items',{'x':True})=={'x':{'expected':True,'actual':None}}

def test_partial(db):
    assert audit(db,'items',{'name':False})=={}

def test_exact(db):
    assert audit(db,'items',{'name':False},exact=True)=={'alias':{'expected':None,'actual':True}}

def test_empty(db):
    assert audit(db,'items',{})=={}

def test_unknown(db):
    with pytest.raises(ValueError):audit(db,'missing',{})

def test_invalid_boolean(db):
    with pytest.raises(ValueError):audit(db,'items',{'name':0})

def test_invalid_name(db):
    with pytest.raises(ValueError):audit(db,'items',{1:True})

def test_invalid_policy(db):
    with pytest.raises(ValueError):audit(db,'items',{},exact=1)
