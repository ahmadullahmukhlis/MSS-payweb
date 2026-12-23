import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from contextlib import contextmanager
from pyweb.horizon_history_retention import *
A="a"*32;B="b"*32
SCOPE={"days":1,"now":200000}
@pytest.fixture
def db():
    e=create_engine("sqlite://");QueueAttempt.__table__.create(e)
    class DB:
        @contextmanager
        def transaction(self):
            with Session(e) as s,s.begin(): yield s
    db=DB()
    with db.transaction() as s:
        s.add_all([QueueAttempt(worker=w,outcome=o,minute=m,runtime_ms=5) for w,o,m in [(A,"done",100),(A,"failed",200),(B,"done",300),(A,"done",3000)]])
    yield db
    e.dispose()
def test_cutoff():
    assert retention_cutoff(1,200000)==1893
def test_scope():
    assert len(retention_filter_criteria(**SCOPE,workers=[A],outcomes=["done"]))==3
def test_count(db):
    assert retention_count(db,**SCOPE,workers=[A])==2
def test_outcomes(db):
    assert retention_outcomes(db,**SCOPE)=={"done":2,"failed":1,"retried":0}
def test_preview(db):
    assert retention_preview_scoped(db,**SCOPE,limit=1)["more"]
def test_prune(db):
    assert retention_prune_scoped(db,**SCOPE,workers=[A])=={"removed":2,"more":False}
    assert retention_count(db,**SCOPE)==1
def test_batches(db):
    assert retention_prune_batches(db,**SCOPE,limit=1,max_batches=2)=={"removed":2,"more":True,"batches":2}
def test_oldest(db):
    assert retention_oldest_minute(db,**SCOPE)==100
def test_runtime(db):
    assert retention_runtime_total(db,**SCOPE)==15
def test_authorized(db):
    with pytest.raises(PermissionError): retention_authorized_prune(db,"u",[A],lambda *a:False,**SCOPE)
    assert retention_authorized_prune(db,"u",[A],lambda *a:True,**SCOPE)["removed"]==2
