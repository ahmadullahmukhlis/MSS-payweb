import pytest
from sqlalchemy import text
from pyweb.database import Database


def test_unclosed_nested_transaction_rejected_before_next_callback():
    db = Database("sqlite://")
    db.execute(text("CREATE TABLE records (id INTEGER)"))
    invoked = []
    try:
        def invalid(session):
            session.execute(text("INSERT INTO records VALUES (1)"))
            session.begin_nested()
        def following(session):
            invoked.append(True)
        with pytest.raises(RuntimeError, match="nested transaction open"):
            db.run_sequence([invalid, following])
        assert not invoked
        assert db.scalar(text("SELECT COUNT(*) FROM records")) == 0
        with pytest.raises(RuntimeError, match="nested transaction open"):
            db.rollback_preview(invalid)
        assert db.scalar(text("SELECT COUNT(*) FROM records")) == 0
        def valid(session):
            with session.begin_nested():
                session.execute(text("INSERT INTO records VALUES (2)"))
            return 2
        assert db.run_sequence([valid]) == (2,)
    finally:
        db.dispose()
