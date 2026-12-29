import pytest
from sqlalchemy import text

from pyweb.database import Database


def test_sequence_rolls_back_premature_commit_and_preserves_normal_commit(tmp_path):
    db = Database("sqlite:///" + str(tmp_path / "sequence.db"))
    try:
        db.execute(text("CREATE TABLE sequence_rows (value INTEGER)"))

        def first(session):
            session.execute(text("INSERT INTO sequence_rows VALUES (1)"))
            return 1

        def premature(session):
            session.commit()

        with pytest.raises(RuntimeError, match="must not commit sequence transaction"):
            db.run_sequence([first, premature])
        assert db.scalar(text("SELECT COUNT(*) FROM sequence_rows")) == 0

        def nested(session):
            with session.begin_nested():
                session.execute(text("INSERT INTO sequence_rows VALUES (2)"))
            return 2

        assert db.run_sequence([first, nested]) == (1, 2)
        assert db.scalar(text("SELECT COUNT(*) FROM sequence_rows")) == 2

        def rollback(session):
            session.rollback()

        with pytest.raises(RuntimeError, match="Callback ended its transaction"):
            db.run_sequence([first, rollback])
        assert db.scalar(text("SELECT COUNT(*) FROM sequence_rows")) == 2
    finally:
        db.dispose()
