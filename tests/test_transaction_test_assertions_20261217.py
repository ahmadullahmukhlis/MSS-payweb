import pytest
import httpx
from pyweb import testing_transaction_boundaries as m
from unittest.mock import patch
from types import SimpleNamespace
from contextlib import nullcontext
from sqlalchemy import Table,Column,Integer,MetaData
table=Table("example",MetaData(),Column("id",Integer,primary_key=True))
def db(rows):return SimpleNamespace(transaction=lambda:nullcontext(SimpleNamespace(execute=lambda q:iter(rows))))

def test_validate_snapshot_limit():
    with pytest.raises(ValueError):m.validate_snapshot_limit(True)

def test_row_snapshot():
    assert m.row_snapshot(db([(1,)]),table)==((1,),)

def test_snapshot_diff():
    assert m.snapshot_diff(((1,),),((2,),))["added"]==((2,),)

def test_assert_snapshot_equal():
    with pytest.raises(AssertionError):m.assert_snapshot_equal(((1,),),((2,),))

def test_assert_unchanged_rows():
    assert m.assert_unchanged_rows(db([(1,)]),table,lambda:3)==3

def test_assert_active_transaction():
    with pytest.raises(AssertionError):m.assert_active_transaction(SimpleNamespace(in_transaction=lambda:False))

def test_assert_no_transaction():
    assert m.assert_no_transaction(SimpleNamespace(in_transaction=lambda:False))

def test_run_isolated():
    with patch.object(m,"isolated_session",return_value=nullcontext("s")):assert m.run_isolated(None,lambda s:s)=="s"

def test_assert_isolated_rollback():
    with patch.object(m,"run_isolated",return_value=2):assert m.assert_isolated_rollback(db([(1,)]),table,lambda s:2)==2

def test_transaction_report():
    s=SimpleNamespace(in_transaction=lambda:True,in_nested_transaction=lambda:False,dirty=[1],new=[],deleted=[]);assert m.transaction_detail_report(s)["dirty"]==1
