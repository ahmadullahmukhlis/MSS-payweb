import pytest
from contextlib import contextmanager
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
from pyweb import database_transaction_after_commit_hooks as m

class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        with self.engine.begin() as c:c.execute(text("CREATE TABLE items (id INTEGER PRIMARY KEY)"))
    @contextmanager
    def transaction(self):
        with Session(self.engine) as s,s.begin():yield s

def test_released_savepoint_rolls_back_with_outer_transaction():
    db=DB();calls=[]
    try:
        with pytest.raises(RuntimeError):
            with m.savepoint_hook_transaction(db) as (s,h):
                with h.savepoint():
                    s.execute(text("INSERT INTO items VALUES (1)"));h.defer_call("a",calls.append,1)
                raise RuntimeError("rollback")
        with db.transaction() as s:assert s.scalar(text("SELECT count(*) FROM items"))==0
        assert calls==[]
    finally:db.engine.dispose()

def test_nested_rollback_restores_hooks():
    db=DB();calls=[]
    try:
        with m.savepoint_hook_transaction(db) as (s,h):
            h.defer_call("a",calls.append,1)
            with pytest.raises(ValueError):
                with h.savepoint():
                    h.cancel("a");h.defer_call("b",calls.append,2);raise ValueError()
        assert calls==[1]
    finally:db.engine.dispose()

def test_async_callbacks_preflight():
    async def invalid():pass
    c=m.CommitCallbacks()
    with pytest.raises(ValueError):c.register_many([("ok",lambda:None),("bad",invalid)])
    assert c.pending()==()
    with pytest.raises(TypeError):c.defer_call("bad",invalid)

def test_invalid_callback_inventory():
    for entries in (None,{"a":1},"a"):
        with pytest.raises(ValueError):m.commit_callback_entries(entries)

def test_invalid_result_and_operation():
    with pytest.raises(ValueError):m.commit_callback_summary({"a":None})
    async def invalid(s):pass
    with pytest.raises(TypeError):m.commit_callback_transaction(None,invalid,[])
