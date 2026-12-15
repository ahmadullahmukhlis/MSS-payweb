import pytest
from pyweb.database import Database
from pyweb.persistent_agent_runs import AgentRun,AgentRuns
from pyweb.agent_run_inventory import run_counts

def test_counts_window_is_owner_scoped():
    db=Database("sqlite:///:memory:")
    AgentRun.__table__.create(db.engine)
    with db.transaction() as s:
        for i,owner,stamp in [(1,"a",9),(2,"a",10),(3,"a",20),(4,"b",15)]:
            s.add(AgentRun(id=f"{i:032x}",owner=owner,state="pending",updated=stamp))
    runs=AgentRuns(db)
    assert run_counts(runs,"a",updated_since=10,updated_before=20)=={"pending":1}
    assert run_counts(runs,"a")=={"pending":3}
    with pytest.raises(ValueError):run_counts(runs,"a",updated_since=20,updated_before=10)
    db.engine.dispose()
