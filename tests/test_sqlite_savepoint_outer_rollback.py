import pytest
from sqlalchemy import text
from pyweb.database import Database

def test_outer_rollback_covers_released_savepoint(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"savepoints.db"))
    try:
        with db.engine.begin() as c:c.execute(text("CREATE TABLE records (id INTEGER PRIMARY KEY)"))
        with pytest.raises(RuntimeError):
            with db.transaction() as s:
                with s.begin_nested():s.execute(text("INSERT INTO records VALUES (1)"))
                raise RuntimeError("rollback")
        with db.transaction() as s:assert s.execute(text("SELECT COUNT(*) FROM records")).scalar_one()==0
        with db.transaction() as s:
            with s.begin_nested():s.execute(text("INSERT INTO records VALUES (2)"))
        with db.transaction() as s:assert s.execute(text("SELECT id FROM records")).scalar_one()==2
    finally:db.engine.dispose()
