from pyweb.database import Database
from pyweb.persistent_agent_runs import AgentRun,AgentRuns

def test_stale_failure_is_conditional(monkeypatch):
    clock=[10]
    monkeypatch.setattr("pyweb.persistent_agent_runs.time.time",lambda:clock[0])
    db=Database("sqlite:///:memory:")
    AgentRun.__table__.create(db.engine)
    runs=AgentRuns(db)
    identity=runs.start("a")
    assert runs.claim("a",identity)
    clock[0]=100
    assert not runs.fail_stale("b",identity,before=50)
    assert not runs.fail_stale("a",identity,before=10)
    assert runs.fail_stale("a",identity,before=50)
    assert runs.get("a",identity)["state"]=="failed"
    assert not runs.finish("a",identity,{"answer":"late"})
    db.engine.dispose()
