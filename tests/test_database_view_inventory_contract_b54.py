import pytest
from sqlalchemy import text
from itertools import repeat
from pyweb.database import Database
from pyweb.database_view_inventory_contract import view_inventory,require_views
@pytest.fixture
def db():
    d=Database('sqlite://')
    with d.engine.begin() as c:
        c.execute(text('CREATE TABLE items (id INTEGER)'))
        c.execute(text('CREATE VIEW report AS SELECT id FROM items'))
        c.execute(text('CREATE VIEW summary AS SELECT count(*) AS total FROM items'))
    yield d;d.engine.dispose()

def test_present(db):
    assert require_views(db,['report'])==['report']

def test_missing(db):
    with pytest.raises(ValueError):require_views(db,['absent'])

def test_diff(db):
    assert view_inventory(db,['report','absent'])=={'present':['report'],'missing':['absent'],'extra':['summary']}

def test_exact(db):
    assert require_views(db,['summary','report'],exact=True)==['report','summary']

def test_extra(db):
    with pytest.raises(ValueError):require_views(db,['report'],exact=True)

def test_not_table(db):
    assert view_inventory(db,['items'])['missing']==['items']

def test_duplicates(db):
    assert require_views(db,['report','report'])==['report']

def test_scalar(db):
    with pytest.raises(ValueError):require_views(db,'report')

def test_infinite(db):
    with pytest.raises(ValueError):require_views(db,repeat('report'))

def test_invalid_mode(db):
    with pytest.raises(ValueError):require_views(db,['report'],exact=1)
