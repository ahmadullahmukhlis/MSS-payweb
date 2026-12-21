import pytest
from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_migration_revision_contract import *
@pytest.fixture
def db():
    d=Database("sqlite://")
    with d.transaction() as s:
        s.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(255))"))
        s.execute(text("INSERT INTO alembic_version VALUES ('a')"))
    try:yield d
    finally:d.dispose()
def policy():return revision_fleet_policy({"main":["a"]})
def test_policy():
    with pytest.raises(ValueError):revision_fleet_policy({"main":[]})
def test_probe(db):assert revision_fleet_probe({"main":db},policy())["main"]["matches"]
def test_evaluate():assert not revision_fleet_evaluate(policy(),{"main":{"matches":False}})["ready"]
def test_report(db):assert revision_fleet_report({"main":db},policy())["ready"]
def test_require(db):
    with pytest.raises(RuntimeError):revision_fleet_require({"main":db},revision_fleet_policy({"main":["b"]}))
def test_health():assert revision_fleet_health({"ready":False,"failed":("main",)})=={"ready":False,"failed":["main"]}
def test_response():assert revision_fleet_response({"ready":False,"failed":("main",)}).status_code==503
def test_endpoint(db):assert revision_fleet_endpoint({"main":db},policy())().status_code==200
def test_changes():assert revision_fleet_changes(policy(),revision_fleet_policy({"main":["b"]}))["changed"]==("main",)
def test_startup(db):assert revision_fleet_startup({"main":db},policy(),lambda r:r["ready"])
