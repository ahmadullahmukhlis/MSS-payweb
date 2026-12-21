import pytest
from sqlalchemy import text
from pyweb.database import Database
from pyweb import database_transaction_savepoint_batch as b
R=[{"index":0,"accepted":False},{"index":1,"accepted":True}]
def test_merge(): assert b.merge_batch_retry(R,[{"index":0,"accepted":True}])[0]["accepted"]
def test_report(): assert b.batch_retry_report(R,[{"index":0,"accepted":True}])["summary"]["accepted"]==2
def test_ratio(): assert b.batch_acceptance_ratio(R)==.5
def test_require():
    with pytest.raises(RuntimeError): b.batch_require_ratio(R,.75)
def test_plan(): assert b.batch_rejected_plan(["a","b"],R)==((0,"a"),)
def test_select(): assert b.batch_selected(["a","b"],[1])==("b",)
def test_process():
    db=Database("sqlite://")
    try:
        with db.transaction() as s:
            s.execute(text("CREATE TABLE t (id INTEGER PRIMARY KEY)"))
            result=b.process_selected_batch(s,[1,2],[1],lambda s,v:s.execute(text("INSERT INTO t VALUES (:v)"),{"v":v}))
            assert result==[{"index":1,"accepted":True}]
    finally: db.dispose()
def test_auth():
    with pytest.raises(PermissionError): b.retry_authorized_batch(None,["a","b"],R,lambda *a:None,actor=1,authorize=lambda *a:False)
def test_ratio_batch():
    db=Database("sqlite://")
    try:
        with db.transaction() as s:
            s.execute(text("CREATE TABLE t (id INTEGER PRIMARY KEY)"))
            with pytest.raises(RuntimeError):
                b.process_ratio_batch(s,[1,1],lambda s,v:s.execute(text("INSERT INTO t VALUES (:v)"),{"v":v}),1)
            assert s.execute(text("SELECT COUNT(*) FROM t")).scalar()==0
    finally: db.dispose()
def test_doc(): assert b.batch_result_documents(R)==tuple(R)
