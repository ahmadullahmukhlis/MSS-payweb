import pytest
from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_transactions import execute_affected_rows, execute_savepoint_steps


@pytest.fixture
def db():
    database=Database("sqlite://")
    with database.engine.begin() as connection:
        connection.execute(text("CREATE TABLE beta_savepoint_items (id INTEGER PRIMARY KEY)"))
    try:yield database
    finally:database.engine.dispose()


def count(db):
    with db.transaction() as session:
        return session.scalar(text("SELECT COUNT(*) FROM beta_savepoint_items"))


def insert(session):
    return session.execute(text("INSERT INTO beta_savepoint_items VALUES (1)")).rowcount


@pytest.mark.parametrize("operation",[
    lambda session:execute_affected_rows(session,text("INSERT INTO beta_savepoint_items VALUES (1)"),expected=1),
    lambda session:execute_savepoint_steps(session,[insert]),
])
def test_first_savepoint_write_rolls_back_with_outer_transaction(db,operation):
    with pytest.raises(RuntimeError,match="abort"):
        with db.transaction() as session:
            operation(session)
            raise RuntimeError("abort")
    assert count(db)==0
    with db.transaction() as session:
        operation(session)
    assert count(db)==1


def test_cardinality_rejection_preserves_outer_transaction(db):
    with db.transaction() as session:
        with pytest.raises(ValueError):
            execute_affected_rows(session,text("INSERT INTO beta_savepoint_items VALUES (1)"),expected=2)
        assert session.scalar(text("SELECT COUNT(*) FROM beta_savepoint_items"))==0
        assert execute_affected_rows(session,text("INSERT INTO beta_savepoint_items VALUES (2)"),expected=1)==1
    assert count(db)==1


def test_failed_step_discards_earlier_step(db):
    def fail(session):raise RuntimeError("step failed")
    with db.transaction() as session:
        with pytest.raises(RuntimeError):
            execute_savepoint_steps(session,[insert,fail])
        assert session.scalar(text("SELECT COUNT(*) FROM beta_savepoint_items"))==0
        insert(session)
    assert count(db)==1
