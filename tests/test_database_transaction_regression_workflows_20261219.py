import pytest
from pyweb import testing_transaction_boundaries as m
from types import SimpleNamespace
from contextlib import nullcontext
def db():
    from sqlalchemy import create_engine
    return SimpleNamespace(engine=create_engine("sqlite://"))

def test_require_transaction():
    with pytest.raises(AssertionError):m.require_transaction(SimpleNamespace(in_transaction=lambda:False))

def test_require_closed_transaction():
    assert m.require_closed_transaction(SimpleNamespace(in_transaction=lambda:False))

def test_capture_rows():
    from sqlalchemy import text
    with m.isolated_session(db()) as s:assert m.capture_rows(s,text("select 1"))==((1,),)

def test_snapshot_query():
    from sqlalchemy import text
    d=db();d.transaction=lambda:m.isolated_session(d)
    assert m.snapshot_query(d,text("select 1"))==((1,),)

def test_assert_snapshot_unchanged():
    from sqlalchemy import text
    d=db();d.transaction=lambda:m.isolated_session(d)
    assert m.assert_snapshot_unchanged(d,text("select 1"),lambda:None)

def test_run_isolated():
    from sqlalchemy import text
    assert m.run_isolated(db(),lambda s:s.scalar(text("select 2")))==2

def test_rollback_scope():
    from sqlalchemy import text
    with m.isolated_session(db()) as s:
        s.execute(text("select 1"))
        with m.rollback_scope(s):assert s.in_nested_transaction()
        assert not s.in_nested_transaction()

def test_assert_savepoint_rollback():
    from sqlalchemy import text
    with m.isolated_session(db()) as s:assert m.assert_savepoint_rollback(s,text("select 1"),lambda s:None)

def test_snapshot_difference():
    assert m.snapshot_difference([(1,)],[(2,)])=={"added":((2,),),"removed":((1,),)}

def test_transaction_report():
    with m.isolated_session(db()) as s:assert m.transaction_report(s)["usable"]
