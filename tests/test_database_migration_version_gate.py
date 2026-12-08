import pytest
from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_migration_version_gate import revision_status,require_revisions

def test_revision():
    db=Database("sqlite://")
    assert revision_status(db,["abc"])["missing"]==["abc"]
    with pytest.raises(RuntimeError):require_revisions(db,["abc"])
    with db.engine.begin() as c:
        c.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL PRIMARY KEY)"))
        c.execute(text("INSERT INTO alembic_version VALUES ('abc')"))
    assert require_revisions(db,["abc"])["ready"]
