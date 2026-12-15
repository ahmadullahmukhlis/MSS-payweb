import pytest
from pyweb.database import Database
from pyweb.persistent_agent_runs import AgentRun,AgentRuns
from pyweb.agent_run_inventory import run_page

def test_exclusive_upper_and_inclusive_lower_cutoff():
    db=Database("sqlite:///:memory:")
    AgentRun.__table__.create(db.engine)
    with db.transaction() as s:
        for i,owner,stamp in [(1,"a",9),(2,"a",10),(3,"a",19),(4,"a",20),(5,"b",15)]:
            s.add(AgentRun(id=f"{i:032x}",owner=owner,state="pending",updated=stamp))
    runs=AgentRuns(db)
    result=run_page(runs,"a",updated_since=10,updated_before=20)
    assert [row["updated"] for row in result["runs"]]==[10,19]
    with pytest.raises(ValueError):run_page(runs,"a",updated_since=20,updated_before=10)
    with pytest.raises(ValueError):run_page(runs,"a",updated_before=True)
    db.engine.dispose()
