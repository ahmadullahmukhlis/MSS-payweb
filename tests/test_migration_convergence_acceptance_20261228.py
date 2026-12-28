import pytest
from types import SimpleNamespace
from sqlalchemy import create_engine,text
from pyweb import database_migration_revision_contract as m

def make(revision):
    e=create_engine("sqlite://")
    with e.begin() as c:
        c.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(255))"))
        c.execute(text("INSERT INTO alembic_version VALUES (:v)"),{"v":revision})
    return SimpleNamespace(engine=e)

def test_fleet_convergence():
    dbs={k:make(v) for k,v in {"a":"new","b":"old","c":"other"}.items()}
    try:
        report=m.revision_fleet_convergence(dbs,{k:["new"] for k in dbs},previous={k:["old"] for k in dbs})
        assert report["states"]=={"a":"target","b":"previous","c":"divergent"}
        assert report["blocked"]==("c",) and not report["complete"]
    finally:
        for db in dbs.values():db.engine.dispose()

def test_optional_unavailable():
    db=make("new")
    try:
        report=m.revision_fleet_convergence({"a":db,"b":None},{"a":["new"],"b":["new"]},previous={"a":["old"],"b":["old"]},optional=["b"])
        assert report["ready"] and not report["complete"] and report["states"]["b"]=="unavailable"
    finally:db.engine.dispose()

def test_invalid_revisions_and_location():
    for values in ([" "],["x\n"]):
        with pytest.raises(ValueError):m.validate_revisions(values)
    with pytest.raises(ValueError):m.deployed_revisions(None,table_name=None)

def test_bad_digest_and_optional():
    with pytest.raises(ValueError):m.revision_policy_require_digest({"expected":{"a":["x"]}},"é"*64)
    with pytest.raises(ValueError):m.revision_fleet_policy({"a":["x"]},optional=[[]])

def test_duplicate_deployed_rows():
    db=make("x")
    try:
        with db.engine.begin() as c:c.execute(text("INSERT INTO alembic_version VALUES ('x')"))
        with pytest.raises(ValueError):m.verify_revisions(db,["x"])
    finally:db.engine.dispose()
