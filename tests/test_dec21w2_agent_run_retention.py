import pytest
from pyweb.agent_run_retention import *
from pyweb.database import Database
A="a"*32
@pytest.fixture
def runs():
    db=Database("sqlite://");AgentRun.__table__.create(db.engine)
    with db.transaction() as s:s.add(AgentRun(id=A,owner="o",state="completed",updated=1))
    try:yield AgentRuns(db)
    finally:db.dispose()
def allow(*args):return True
def plan(runs):return retention_plan(runs,1,"o",allow,before=2)
def test_options():
    with pytest.raises(ValueError):retention_options("o",0,501)
def test_permission():
    with pytest.raises(PermissionError):retention_permission(None,"o",2,allow)
def test_selection():
    with pytest.raises(ValueError):retention_selection([{"id":A,"state":"running","updated":1}])
def test_plan(runs):assert plan(runs)["items"][0]["id"]==A
def test_protect(runs):assert retention_protect(plan(runs),[A])["items"]==()
def test_report(runs):assert retention_report(plan(runs))["states"]=={"completed":1}
def test_digest(runs):assert len(retention_plan_digest(plan(runs)))==64
def test_apply(runs):
    p=plan(runs)
    with pytest.raises(PermissionError):retention_apply(runs,1,p,allow,confirm=lambda _:False)
    assert retention_apply(runs,1,p,allow,confirm=allow)==1
def test_cutoff():assert retention_age_cutoff(100,10)==90
def test_age(runs):assert retention_plan_for_age(runs,1,"o",allow,now=12,seconds=10)["items"][0]["id"]==A
