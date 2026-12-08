from pyweb.database import Database
from pyweb.persistent_agent_runs import AgentRun,AgentRuns

def test_lifecycle():
    db=Database("sqlite://")
    AgentRun.__table__.create(db.engine)
    runs=AgentRuns(db)
    identity=runs.start("a")
    assert runs.get("b",identity) is None
    assert not runs.claim("b",identity)
    assert runs.claim("a",identity)
    assert not runs.claim("a",identity)
    assert runs.finish("a",identity,{"answer":"ok"})
    assert not runs.finish("a",identity,{},failed=True)
    assert runs.get("a",identity)["output"]=={"answer":"ok"}
