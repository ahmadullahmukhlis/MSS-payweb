import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from contextlib import contextmanager
from pyweb.horizon_failed_job_removal import *

@pytest.fixture
def queue():
    e=create_engine("sqlite://");Job.__table__.create(e)
    class DB:
        @contextmanager
        def transaction(self):
            with Session(e) as s,s.begin(): yield s
    q=Queue(DB())
    with q.db.transaction() as s:
        s.add_all([Job(id=i,name="work",payload="{}",state="failed",attempts=3,available=10*i) for i in (1,2)])
    yield q
    e.dispose()
def allow(*args): return True

def test_selection():
    assert removal_selection([2,1])==(1,2)
def test_preview(queue):
    assert removal_preview(queue,"u",[1],allow)[0]["available"]==10
    with pytest.raises(PermissionError): removal_preview(queue,"u",[1],lambda *a:False)
def test_validation(queue):
    with pytest.raises(ValueError): validate_removal_rows([{"id":1}])
def test_digest(queue):
    assert len(removal_digest(removal_preview(queue,"u",[1],allow)))==64
def test_review(queue):
    assert removal_review(queue,"u",[1],allow)["jobs"][0]["id"]==1
def test_forget(queue):
    plan=removal_review(queue,"u",[1,2],allow)
    with queue.db.transaction() as s: s.get(Job,2).attempts=4
    with pytest.raises(RuntimeError): forget_reviewed_jobs(queue,"u",plan["jobs"],allow,expected_digest=plan["digest"])
    with queue.db.transaction() as s: assert s.get(Job,1) is not None
    plan=removal_review(queue,"u",[1,2],allow)
    assert forget_reviewed_jobs(queue,"u",plan["jobs"],allow,expected_digest=plan["digest"])=={"removed":2}
def test_summary(queue):
    assert removal_preview_summary(removal_preview(queue,"u",[1,2],allow))["attempts"]==6
def test_cutoff(queue):
    assert len(removal_select_before(removal_preview(queue,"u",[1,2],allow),15))==1
def test_handler(queue):
    assert removal_select_handlers(removal_preview(queue,"u",[1],allow),["other"])==()
def test_change(queue):
    rows=removal_preview(queue,"u",[1],allow)
    assert removal_change_report(rows,[{**rows[0],"attempts":4}])["changed"]==(1,)
