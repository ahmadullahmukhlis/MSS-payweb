import pytest
from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_migration_version_gate import revision_status,require_revisions
@pytest.fixture
def db():
    d=Database('sqlite://')
    with d.engine.begin() as c:
        c.execute(text('CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL PRIMARY KEY)'))
        c.execute(text("INSERT INTO alembic_version VALUES ('a'), ('b')"))
    yield d
    d.engine.dispose()

def test_exact_heads(db):
    assert revision_status(db,['b','a'])['ready']

def test_missing_head(db):
    assert revision_status(db,['a','b','c'])['missing']==['c']

def test_unexpected_head(db):
    assert revision_status(db,['a'])['unexpected']==['b']

def test_both_differences(db):
    assert revision_status(db,['c'])=={'ready':False,'missing':['c'],'unexpected':['a','b']}

def test_required(db):
    assert require_revisions(db,['a','b'])['ready']

def test_required_failure(db):
    with pytest.raises(RuntimeError): require_revisions(db,['a'])

def test_scalar_rejected(db):
    with pytest.raises(ValueError): revision_status(db,'ab')

def test_duplicates(db):
    with pytest.raises(ValueError): revision_status(db,['a','a'])

def test_invalid_revision(db):
    with pytest.raises(ValueError): revision_status(db,['a\nb'])

def test_inventory_bound(db):
    with pytest.raises(ValueError): revision_status(db,[str(i) for i in range(101)])
