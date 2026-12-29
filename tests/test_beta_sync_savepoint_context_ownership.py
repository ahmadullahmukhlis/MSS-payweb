import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from pyweb.orm_tools import savepoint


def test_savepoint_context_rejects_unclosed_child_and_preserves_outer():
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as conn:
            conn.execute(text("CREATE TABLE records (id INTEGER)"))
        with Session(engine) as session, session.begin():
            session.execute(text("INSERT INTO records VALUES (1)"))
            with pytest.raises(RuntimeError, match="nested transaction open"):
                with savepoint(session):
                    session.execute(text("INSERT INTO records VALUES (2)"))
                    session.begin_nested()
            assert session.scalar(text("SELECT COUNT(*) FROM records")) == 1
            with savepoint(session):
                with session.begin_nested():
                    session.execute(text("INSERT INTO records VALUES (3)"))
            assert session.scalar(text("SELECT SUM(id) FROM records")) == 4
    finally:
        engine.dispose()
