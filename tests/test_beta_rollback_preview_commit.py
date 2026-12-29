import pytest
from sqlalchemy import text

from pyweb.database import Database


@pytest.fixture
def db(tmp_path):
    database = Database("sqlite:///" + str(tmp_path / "preview.db"))
    database.execute(text("CREATE TABLE preview (value INTEGER)"))
    try:
        yield database
    finally:
        database.dispose()


def test_preview_rejects_callback_commit_before_persistence(db):
    def callback(session):
        session.execute(text("INSERT INTO preview VALUES (1)"))
        session.commit()

    with pytest.raises(RuntimeError, match="must not commit preview transaction"):
        db.rollback_preview(callback)
    assert db.scalar(text("SELECT COUNT(*) FROM preview")) == 0


def test_preview_can_release_nested_savepoint_without_persisting(db):
    def callback(session):
        with session.begin_nested():
            session.execute(text("INSERT INTO preview VALUES (2)"))
        return session.scalar(text("SELECT COUNT(*) FROM preview"))

    assert db.rollback_preview(callback) == 1
    assert db.scalar(text("SELECT COUNT(*) FROM preview")) == 0


def test_preview_normal_transactions_unaffected(db):
    with db.transaction() as session:
        session.execute(text("INSERT INTO preview VALUES (3)"))
    assert db.scalar(text("SELECT COUNT(*) FROM preview")) == 1
