from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.queue import Queue,Job
from pyweb.horizon_job_backlog import job_admission_metrics

class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        Job.__table__.create(self.engine)
        self.calls=0
    @contextmanager
    def transaction(self):
        self.calls+=1
        with Session(self.engine) as s,s.begin():
            yield s

def queue():
    db=DB()
    q=Queue(db)
    for name in ("a","b","empty","hidden"):
        q.register(name,lambda p:p)
    with db.transaction() as s:
        for name,state,available,lease in [
            ("a","pending",50,None),("a","pending",100,None),("a","pending",110,None),
            ("a","running",0,100),("a","running",0,101),("a","running",0,None),
            ("b","pending",102,None),("b","failed",0,None),("hidden","pending",0,None)]:
            s.add(Job(name=name,payload="{}",state=state,available=available,lease_until=lease))
    return q

def test_metrics_scope_boundaries_and_empty_handler():
    q=queue()
    before=q.db.calls
    result=job_admission_metrics(q,"u",["b","a","empty"],lambda *a:True,now=100)
    assert q.db.calls==before+1
    assert result["totals"]=={"due":2,"scheduled":2,"running_live":1,"running_expired":1,"running_missing":1}
    assert result["oldest_due_seconds"]==50
    assert result["next_due_in_seconds"]==2
    assert [row["name"] for row in result["jobs"]]==["b","a","empty"]
    assert result["jobs"][-1]["oldest_due_seconds"] is None

def test_authorization_preflight():
    q=queue()
    before=q.db.calls
    with pytest.raises(PermissionError):
        job_admission_metrics(q,"u",["a","b"],lambda a,n:n=="a",now=100)
    assert q.db.calls==before

@pytest.mark.parametrize("names",[[],["a","a"],["unknown"]])
def test_selection_validation(names):
    with pytest.raises(ValueError):
        job_admission_metrics(queue(),"u",names,lambda *a:True,now=100)

def test_async_authorizer_rejected():
    async def authorize(*args):
        return True
    with pytest.raises(TypeError):
        job_admission_metrics(queue(),"u",["a"],authorize,now=100)
