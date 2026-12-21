from pyweb import database_view_inventory_contract as m
from sqlalchemy import create_engine
from types import SimpleNamespace
import pytest
@pytest.fixture
def db():
    engine=create_engine('sqlite://')
    with engine.begin() as c:
        c.exec_driver_sql('CREATE VIEW alpha AS SELECT 1 AS id')
        c.exec_driver_sql('CREATE VIEW beta AS SELECT 2 AS id')
    yield SimpleNamespace(engine=engine)
    engine.dispose()

def test_view_exists(db):
    assert m.view_exists(db,'alpha')

def test_view_count(db):
    assert m.view_count(db)==2

def test_views_with_prefix(db):
    assert m.views_with_prefix(db,'al')==('alpha',)

def test_view_definition_digest(db):
    assert len(m.view_definition_digest(db,'alpha'))==64

def test_view_digest_inventory(db):
    assert m.view_digest_inventory(db,['alpha','missing'])['missing'] is None

def test_view_digest_mismatches(db):
    assert m.view_digest_mismatches(db,{'alpha':m.view_definition_digest(db,'alpha')})=={}

def test_require_view_digests(db):
    assert m.require_view_digests(db,{'alpha':m.view_definition_digest(db,'alpha')})

def test_view_coverage(db):
    assert m.view_coverage(db,['alpha','missing'])=={'present':1,'missing':1,'extra':1}

def test_view_release_ready(db):
    assert m.view_release_ready(db,['alpha']) and not m.view_release_ready(db,['alpha'],exact=True)

def test_view_snapshot(db):
    assert set(m.view_snapshot(db))=={'alpha','beta'}

def test_budget(db):
    with pytest.raises(ValueError): m.view_snapshot(db,maximum=1)
