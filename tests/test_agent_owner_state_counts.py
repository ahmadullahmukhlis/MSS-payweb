from pyweb.database import Database
from pyweb.persistent_agent_runs import AgentRun,AgentRuns
from pyweb.agent_run_inventory import run_counts

def test_run_counts_are_owner_scoped():
    db=Database("sqlite:///:memory:")
    AgentRun.__table__.create(db.engine)
    runs=AgentRuns(db)
    a=runs.start("a");runs.start("a");runs.start("b")
    runs.claim("a",a)
    assert run_counts(runs,"a")=={"pending":1,"running":1}
    assert run_counts(runs,"b")=={"pending":1}
    assert run_counts(runs,"c")=={}
    db.engine.dispose()
