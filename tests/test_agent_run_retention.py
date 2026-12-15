import pytest
from pyweb import Database
from pyweb.persistent_agent_runs import AgentRuns,AgentRun
from pyweb.agent_run_retention import prune_terminal_runs

def test_terminal_retention_preserves_running_foreign_and_recent_runs(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"retention.db"))
    AgentRun.__table__.create(db.engine)
    runs=AgentRuns(db)
    try:
        with db.transaction() as s:
            for i,owner,state,updated in [(1,"alice","completed",9),(2,"alice","failed",9),(3,"alice","running",1),(4,"alice","pending",1),(5,"bob","failed",1),(6,"alice","completed",10)]:
                s.add(AgentRun(id=f"{i:032x}",owner=owner,state=state,updated=updated))
        with pytest.raises(PermissionError):
            prune_terminal_runs(runs,1,"alice",lambda *args:False,before=10)
        allow=lambda actor,owner,before:actor==1 and owner=="alice" and before==10
        assert prune_terminal_runs(runs,1,"alice",allow,before=10,limit=1)=={"removed":1,"more":True}
        assert prune_terminal_runs(runs,1,"alice",allow,before=10,limit=1)=={"removed":1,"more":False}
        with db.transaction() as s:
            assert {row.id for row in s.query(AgentRun).all()}=={f"{i:032x}" for i in (3,4,5,6)}
    finally:db.engine.dispose()
