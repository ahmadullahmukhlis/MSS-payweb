import pytest
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
from pyweb.orm_query_savepoint import savepoint,execute_isolated

def test_savepoint():
    with Session(create_engine("sqlite://")) as s:
        s.execute(text("CREATE TABLE items (id INTEGER PRIMARY KEY)"))
        s.execute(text("INSERT INTO items VALUES (1)"))
        with savepoint(s):
            s.execute(text("INSERT INTO items VALUES (2)"))
        with pytest.raises(RuntimeError):
            with savepoint(s):
                s.execute(text("INSERT INTO items VALUES (3)"))
                raise RuntimeError("abort")
        assert s.execute(text("SELECT id FROM items ORDER BY id")).scalars().all()==[1,2]
        assert execute_isolated(s,lambda db:db.execute(text("SELECT 42")).scalar_one())==42
        assert s.in_transaction()
        with pytest.raises(TypeError): execute_isolated(s,None)
        s.rollback()
