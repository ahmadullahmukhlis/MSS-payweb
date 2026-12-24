from contextvars import copy_context
import pytest
from sqlalchemy import text
from pyweb.database import Database
from pyweb.monitoring_sql_statement_count_scope import StatementCounter,nested_statement_scope,budgeted_statement_scope

def test_copied_context_cannot_mutate_completed_scope():
    db=Database("sqlite://")
    counter=StatementCounter(db.engine)
    try:
        with db.engine.connect() as conn:
            with counter.scope() as result:
                copied=copy_context()
                conn.execute(text("select 1"))
            copied.run(conn.execute,text("select 2"))
            assert result=={"statements":1}
    finally:counter.close()

def test_nested_scope_copied_parent_and_expired_child():
    db=Database("sqlite://")
    counter=StatementCounter(db.engine)
    try:
        with db.engine.connect() as conn:
            with counter.scope() as outer:
                outer_copy=copy_context()
                with nested_statement_scope(counter) as inner:
                    inner_copy=copy_context()
                    conn.execute(text("select 1"))
                inner_copy.run(conn.execute,text("select 2"))
                assert inner=={"statements":1}
                assert outer=={"statements":1}
            def late_child():
                with nested_statement_scope(counter) as child:
                    conn.execute(text("select 3"))
                assert child["statements"]==1
            outer_copy.run(late_child)
            assert outer=={"statements":1}
    finally:counter.close()

def test_failed_budget_rolls_up_once():
    db=Database("sqlite://")
    counter=StatementCounter(db.engine)
    try:
        with db.engine.connect() as conn,counter.scope() as outer:
            with pytest.raises(RuntimeError,match="budget"):
                with budgeted_statement_scope(counter,0):
                    conn.execute(text("select 1"))
            assert outer["statements"]==1
    finally:counter.close()
    counter.close()
    with pytest.raises(RuntimeError):
        with counter.scope():pass
