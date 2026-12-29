import pytest
from sqlalchemy import text
from pyweb.database import Database
from pyweb.orm_tools import savepoint


def test_owned_savepoint_rejects_outer_commit_and_keeps_outer_transaction(tmp_path):
    db = Database("sqlite:///" + str(tmp_path / "owned.db"))
    try:
        db.execute(text("CREATE TABLE records (value INTEGER)"))
        with db.transaction() as session:
            session.execute(text("INSERT INTO records VALUES (1)"))
            with pytest.raises(RuntimeError, match="must not commit owned savepoint"):
                with savepoint(session):
                    session.execute(text("INSERT INTO records VALUES (2)"))
                    session.commit()
            assert session.in_transaction()
            assert session.scalar(text("SELECT COUNT(*) FROM records")) == 1
            with savepoint(session):
                with session.begin_nested():
                    session.execute(text("INSERT INTO records VALUES (3)"))
            assert session.scalar(text("SELECT COUNT(*) FROM records")) == 2
        assert db.scalar(text("SELECT SUM(value) FROM records")) == 4
    finally:
        db.dispose()
