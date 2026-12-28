import pytest
from pyweb import database_transaction_savepoint_batch as m
from unittest.mock import patch
def outcomes():return [{"index":0,"accepted":True},{"index":1,"accepted":False}]

def test_validate_results():
    with pytest.raises(ValueError):
        m.validate_results([{"index":2,"accepted":True}])

def test_accepted_indices():
    assert m.accepted_indices(outcomes())==(0,)

def test_rejected_indices():
    assert m.rejected_indices(outcomes())==(1,)

def test_batch_summary():
    assert m.batch_summary(outcomes())=={"total":2,"accepted":1,"rejected":1}

def test_accepted_items():
    assert m.accepted_items(["a","b"],outcomes())==("a",)

def test_rejected_items():
    assert m.rejected_items(["a","b"],outcomes())==("b",)

def test_require_all_accepted():
    with pytest.raises(RuntimeError):
        m.require_all_accepted(outcomes())

def test_process_batch_report():
    with patch.object(m,"process_batch",return_value=outcomes()):assert m.process_batch_report(None,[],None)["summary"]["rejected"]==1

def test_process_strict_batch():
    from pyweb.database import Database
    from sqlalchemy import text
    db=Database("sqlite://")
    try:
        with db.transaction() as session:
            session.execute(text("CREATE TABLE strict_batch (id INTEGER PRIMARY KEY)"))
            def insert(s,item):
                s.execute(text("INSERT INTO strict_batch VALUES (:id)"),{"id":item})
            with pytest.raises(RuntimeError,match="rejected"):
                m.process_strict_batch(session,[1,1],insert)
            assert session.execute(text("SELECT id FROM strict_batch")).all()==[]
            assert m.process_strict_batch(session,[2,3],insert)==[
                {"index":0,"accepted":True},{"index":1,"accepted":True}]
    finally:db.engine.dispose()

def test_retry_rejected_batch():
    with patch.object(m,"process_batch",return_value=[{"index":0,"accepted":True}]):assert m.retry_rejected_batch(None,["a","b"],outcomes(),None)==[{"index":1,"accepted":True}]
