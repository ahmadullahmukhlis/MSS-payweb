import pytest
from sqlalchemy import text
from pyweb.database import Database


def test_run_preserves_transaction_ownership(tmp_path):
    db = Database("sqlite:///" + str(tmp_path / "run.db"))
    try:
        db.execute(text("CREATE TABLE run_rows (value INTEGER)"))

        def bad(session):
            session.execute(text("INSERT INTO run_rows VALUES (1)"))
            session.commit()

        with pytest.raises(RuntimeError, match="must not commit sequence transaction"):
            db.run(bad)
        assert db.scalar(text("SELECT COUNT(*) FROM run_rows")) == 0

        def good(session):
            with session.begin_nested():
                session.execute(text("INSERT INTO run_rows VALUES (2)"))
            return "result"

        assert db.run(good) == "result"
        assert db.scalar(text("SELECT COUNT(*) FROM run_rows")) == 1

        def rolled_back(session):
            session.rollback()

        with pytest.raises(RuntimeError, match="Callback ended its transaction"):
            db.run(rolled_back)
    finally:
        db.dispose()
