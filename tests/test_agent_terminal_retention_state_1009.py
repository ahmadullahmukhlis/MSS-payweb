import pytest
from pyweb.database import Database
from pyweb.persistent_agent_runs import AgentRun,AgentRuns
from pyweb.agent_run_inventory import prune_terminal_runs

def test_retention_state_is_owner_scoped():
    db=Database("sqlite:///:memory:")
    AgentRun.__table__.create(db.engine)
    with db.transaction() as s:
        for i,owner,state in [(1,"a","completed"),(2,"a","failed"),(3,"b","failed"),(4,"a","running")]:
            s.add(AgentRun(id=f"{i:032x}",owner=owner,state=state,updated=10))
    runs=AgentRuns(db)
    assert prune_terminal_runs(runs,"a",before=20,state="failed")=={"removed":1,"more":False}
    for i,owner in [(1,"a"),(3,"b"),(4,"a")]:
        assert runs.get(owner,f"{i:032x}") is not None
    with pytest.raises(ValueError):prune_terminal_runs(runs,"a",before=20,state="running")
    db.engine.dispose()
