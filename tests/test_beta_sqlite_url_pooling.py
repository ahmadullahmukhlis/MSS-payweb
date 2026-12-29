from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import text
from sqlalchemy.engine import URL
from sqlalchemy.pool import StaticPool

from pyweb.database import Database


@pytest.mark.parametrize("url", [
    "sqlite://",
    "sqlite+pysqlite://",
    "sqlite:///:memory:",
    "sqlite:///:memory:?timeout=5",
    URL.create("sqlite+pysqlite", database=":memory:"),
])
def test_memory_database_visible_from_another_thread(url):
    db = Database(url)
    try:
        assert isinstance(db.engine.pool, StaticPool)
        db.execute(text("CREATE TABLE beta_pool (value INTEGER)"))
        db.execute(text("INSERT INTO beta_pool VALUES (7)"))
        with ThreadPoolExecutor(max_workers=1) as executor:
            assert executor.submit(db.scalar, text("SELECT value FROM beta_pool")).result() == 7
        assert db.scalar(text("PRAGMA foreign_keys")) == 1
        with pytest.raises(RuntimeError):
            with db.transaction() as session:
                session.execute(text("INSERT INTO beta_pool VALUES (8)"))
                raise RuntimeError("rollback")
        assert db.scalar(text("SELECT COUNT(*) FROM beta_pool")) == 1
    finally:
        db.dispose()


def test_file_url_does_not_use_static_pool(tmp_path):
    db = Database(URL.create("sqlite+pysqlite", database=str(tmp_path / "beta.db")))
    try:
        assert not isinstance(db.engine.pool, StaticPool)
        assert db.ping()
    finally:
        db.dispose()
