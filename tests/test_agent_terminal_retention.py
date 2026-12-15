from pyweb.database import Database
from pyweb.persistent_agent_runs import AgentRuns,AgentRun
from pyweb.agent_run_inventory import prune_terminal_runs

def test_pruning_preserves_other_owners_active_and_recent_runs():
    db=Database("sqlite:///:memory:")
    AgentRun.__table__.create(db.engine)
    runs=AgentRuns(db)
    with db.transaction() as s:
        for i,owner,state,stamp in [(1,"a","completed",1),(2,"a","failed",2),(3,"b","completed",1),(4,"a","running",1),(5,"a","failed",100)]:
            s.add(AgentRun(id=f"{i:032x}",owner=owner,state=state,updated=stamp))
    assert prune_terminal_runs(runs,"a",before=50,limit=1)=={"removed":1,"more":True}
    assert prune_terminal_runs(runs,"a",before=50)=={"removed":1,"more":False}
    assert runs.get("b",f"{3:032x}") is not None
    assert runs.get("a",f"{4:032x}") is not None
    assert runs.get("a",f"{5:032x}") is not None
    db.engine.dispose()
