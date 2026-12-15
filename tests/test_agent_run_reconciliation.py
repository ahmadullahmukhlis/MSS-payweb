import pytest
from pyweb import Database
from pyweb.persistent_agent_runs import AgentRuns,AgentRun
from pyweb.agent_run_reconciliation import stalled_runs,reconcile_abandoned
def test_reconciliation_never_replays_agent(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"runs.db"));AgentRun.__table__.create(db.engine)
    runs=AgentRuns(db);allow=lambda *args:True
    try:
        one=runs.start("alice");other=runs.start("bob")
        assert runs.claim("alice",one) and runs.claim("bob",other)
        stamp=runs.get("alice",one)["updated"]
        assert stalled_runs(runs,1,"alice",allow,before=stamp)["runs"]==[{"id":one,"updated":stamp}]
        with pytest.raises(PermissionError):
            reconcile_abandoned(runs,1,"alice",one,allow,expected_updated=stamp,confirm_abandoned=lambda *a:False)
        assert not reconcile_abandoned(runs,1,"alice",one,allow,expected_updated=stamp+1,confirm_abandoned=allow)
        assert reconcile_abandoned(runs,1,"alice",one,allow,expected_updated=stamp,confirm_abandoned=allow)
        assert runs.get("alice",one)["state"]=="failed"
        assert not runs.claim("alice",one)
        assert runs.get("bob",other)["state"]=="running"
    finally:db.engine.dispose()
