from pyweb import database_migration_revision_contract as m
from sqlalchemy import create_engine
from types import SimpleNamespace
import pytest
@pytest.fixture
def db():
    engine=create_engine('sqlite://')
    with engine.begin() as c:
        c.exec_driver_sql('CREATE TABLE alembic_version (version_num VARCHAR(255) PRIMARY KEY)')
        c.exec_driver_sql("INSERT INTO alembic_version VALUES ('r1')")
    yield SimpleNamespace(engine=engine)
    engine.dispose()

def test_revision_count(db):
    assert m.revision_count(db)==1

def test_revision_present(db):
    assert m.revision_present(db,'r1')

def test_revision_coverage(db):
    assert m.revision_coverage(['r1','r2'],['r1'])==0.5

def test_revision_require_subset(db):
    assert m.revision_require_subset(['r1'],['r1','r2'])==('r1','r2')

def test_revision_disjoint(db):
    assert m.revision_disjoint(['r1'],['r2'])

def test_revision_document(db):
    assert m.revision_document(['r2','r1'])=={'revisions':['r1','r2']}

def test_revision_from_document(db):
    assert m.revision_from_document(m.revision_document(['r1']))==('r1',)

def test_revision_snapshot(db):
    assert m.revision_snapshot(db)=={'revisions':['r1']}

def test_revision_require_single(db):
    assert m.revision_require_single(db)=='r1'

def test_revision_batch_report(db):
    assert m.revision_batch_report({'default':db},{'default':['r1']})['default']['matches']

def test_missing_revision(db):
    with pytest.raises(RuntimeError): m.revision_require_subset(['r2'],m.deployed_revisions(db))
