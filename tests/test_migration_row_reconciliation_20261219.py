import pytest
from pyweb import database_migration_table_row_contract as m
from sqlalchemy import create_engine,MetaData,Table,Column,Integer
from sqlalchemy.orm import Session
def fixture():
    engine=create_engine("sqlite://")
    meta=MetaData()
    table=Table("items",meta,Column("id",Integer))
    meta.create_all(engine)
    return Session(engine),table

def test_validate_bounds():
    with pytest.raises(ValueError):m.validate_bounds(2,1)

def test_row_count():
    s,t=fixture()
    with s:
        s.execute(t.insert().values(id=1))
        assert m.row_count(s,t,predicate=t.c.id==1)==1

def test_count_within_bounds():
    assert not m.count_within_bounds(4,maximum=3)

def test_count_report():
    s,t=fixture()
    with s:assert m.count_report(s,t,minimum=1)["valid"] is False

def test_require_filtered_count():
    s,t=fixture()
    with s,pytest.raises(RuntimeError):m.require_filtered_count(s,t,minimum=1)

def test_snapshot_counts():
    s,t=fixture()
    with s:assert m.snapshot_counts(s,{"items":t})=={"items":0}

def test_count_deltas():
    assert m.count_deltas({"a":3},{"a":1})=={"a":-2}

def test_reconciliation_report():
    assert m.reconciliation_report({"a":1},{"a":2},expected={"a":1})["mismatches"]=={}

def test_require_reconciled():
    with pytest.raises(RuntimeError):m.require_reconciled({"a":2},{"a":1})

def test_verify_after_operation():
    s,t=fixture()
    with s,s.begin():
        assert m.verify_after_operation(s,{"a":t},lambda sess:sess.execute(t.insert().values(id=1)),expected={"a":1})["deltas"]=={"a":1}
