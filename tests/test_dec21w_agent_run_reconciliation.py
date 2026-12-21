import pytest
from pyweb.agent_run_reconciliation import *
from pyweb.database import Database
A="a"*32
def row():return {"id":A,"updated":1}
@pytest.fixture
def runs():
    db=Database("sqlite://");AgentRun.__table__.create(db.engine)
    with db.transaction() as s:s.add(AgentRun(id=A,owner="owner",state="running",updated=1))
    try:yield AgentRuns(db)
    finally:db.dispose()
def allow(*args):return True
def test_selection():
    with pytest.raises(ValueError):reconciliation_selection([row(),row()])
def test_authorize():
    with pytest.raises(PermissionError):reconciliation_authorize(None,"owner",allow,"inspect")
def test_collect(runs):assert reconciliation_collect(runs,1,"owner",allow,before=1)["runs"]==(row(),)
def test_confirm():
    with pytest.raises(PermissionError):reconciliation_confirm("owner",[row()],lambda *_:False)
def test_batch(runs):assert reconcile_batch(runs,1,"owner",[row()],allow,confirm_abandoned=allow,clock=lambda:2)==(A,)
def test_dry(runs):assert reconciliation_dry_run(runs,1,"owner",allow,before=1)["complete"]
def test_plan(runs):
    plan=reconciliation_dry_run(runs,1,"owner",allow,before=1)
    assert reconciliation_apply_plan(runs,1,plan,allow,confirm_abandoned=allow,clock=lambda:2)==(A,)
def test_age():assert reconciliation_age_report([row()],3)=={A:2}
def test_oldest():assert reconciliation_oldest([row()])==A
def test_digest(runs):assert len(reconciliation_plan_digest(reconciliation_dry_run(runs,1,"owner",allow,before=1)))==64
