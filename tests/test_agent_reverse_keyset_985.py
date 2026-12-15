import pytest
from pyweb.database import Database
from pyweb.persistent_agent_runs import AgentRun,AgentRuns
from pyweb.agent_run_inventory import run_page

def test_reverse_keyset():
    db=Database("sqlite:///:memory:")
    AgentRun.__table__.create(db.engine)
    with db.transaction() as s:
        for i,owner in [(1,"a"),(2,"a"),(3,"b"),(4,"a")]:
            s.add(AgentRun(id=f"{i:032x}",owner=owner,state="pending",updated=1))
    runs=AgentRuns(db)
    page=run_page(runs,"a",limit=2,descending=True)
    assert [x["id"] for x in page["runs"]]==[f"{4:032x}",f"{2:032x}"]
    next_page=run_page(runs,"a",after=page["next_after"],descending=True)
    assert [x["id"] for x in next_page["runs"]]==[f"{1:032x}"]
    assert next_page["next_after"] is None
    with pytest.raises(ValueError):run_page(runs,"a",descending=1)
    db.engine.dispose()
