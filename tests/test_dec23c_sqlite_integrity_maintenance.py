from pyweb.database_sqlite_integrity_check import *
from sqlalchemy import create_engine
from types import SimpleNamespace
import pytest
@pytest.fixture
def db():
    e=create_engine("sqlite://")
    with e.begin() as c:
        c.exec_driver_sql("CREATE TABLE p (id INTEGER PRIMARY KEY)")
        c.exec_driver_sql("CREATE TABLE child (id INTEGER PRIMARY KEY, pid INTEGER REFERENCES p(id))")
        c.exec_driver_sql("INSERT INTO child VALUES (1,9)")
    yield SimpleNamespace(engine=e)
    e.dispose()
def foreign_key_test(db):
    with pytest.raises(RuntimeError): sqlite_require_foreign_keys(db)
    return True

def test_sqlite_foreign_key_enabled(db):
    assert type(sqlite_foreign_key_enabled(db)) is bool

def test_sqlite_foreign_key_violations(db):
    assert sqlite_foreign_key_violations(db)["violations"][0]["table"]=="child"

def test_sqlite_require_integrity(db):
    assert sqlite_require_integrity(db)["healthy"]

def test_sqlite_require_foreign_keys(db):
    assert foreign_key_test(db)

def test_sqlite_maintenance_report(db):
    assert sqlite_maintenance_report(db)["page_size"]>0

def test_sqlite_allocated_bytes(db):
    assert sqlite_allocated_bytes(db)>0

def test_sqlite_unused_bytes(db):
    assert sqlite_unused_bytes(db)>=0

def test_sqlite_journal_mode(db):
    assert sqlite_journal_mode(db)=="memory"

def test_sqlite_health_report(db):
    assert not sqlite_health_report(db)["healthy"]

def test_sqlite_require_schema_version(db):
    assert sqlite_require_schema_version(db,0)==0
