import pytest
from sqlalchemy import text
from pathlib import Path
import importlib
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/database/src"))
    return importlib.import_module("mss_pyweb_database")
@pytest.fixture
def db(pkg):
    d=pkg.Database("sqlite://")
    with d.engine.begin() as c:c.execute(text("CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT)"))
    yield d
    d.engine.dispose()
def test_ready(pkg,db):assert pkg.readiness(db,{"products":["id","name"]})["ready"]
def test_missing_table(pkg,db):assert pkg.readiness(db,{"missing":["id"]})["problems"]=={"missing":{"missing_table":True}}
def test_missing_column(pkg,db):assert pkg.readiness(db,{"products":["price"]})["problems"]["products"]["missing_columns"]==["price"]
def test_empty(pkg,db):assert pkg.readiness(db,{})["ready"]
def test_connection(pkg,db):assert pkg.readiness(db,{})["connection"]
def test_schema_checked(pkg,db):assert pkg.readiness(db,{})["schema_checked"]
def test_bad_requirements(pkg,db):
    with pytest.raises(ValueError):pkg.readiness(db,{"products":"id"})
def test_bad_schema(pkg,db):
    with pytest.raises(ValueError):pkg.readiness(db,{},schema="")
def test_offline(pkg,tmp_path):
    d=pkg.Database("sqlite:///"+str(tmp_path/"absent"/"db.sqlite"))
    try:assert not pkg.readiness(d,{})["connection"]
    finally:d.engine.dispose()
def test_exports(pkg):assert all(hasattr(pkg,n) for n in pkg.__all__)
