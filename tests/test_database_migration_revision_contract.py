import pytest
from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_migration_revision_contract import verify_revisions
def test_revision():
    db=Database("sqlite://")
    with db.engine.begin() as conn:
        conn.execute(text("create table alembic_version (version_num varchar(32) primary key)"))
        conn.execute(text("insert into alembic_version values ('abc')"))
    assert verify_revisions(db,["abc"])==["abc"]
    with pytest.raises(RuntimeError):verify_revisions(db,["def"])
