from pyweb.database import Database
from pyweb.persistent_agent_runs import AgentRun,AgentRuns

def test_heartbeat_only_running_owned_job(monkeypatch):
    db=Database("sqlite:///:memory:")
    AgentRun.__table__.create(db.engine)
    runs=AgentRuns(db)
    identity=runs.start("owner")
    assert not runs.heartbeat("owner",identity)
    assert runs.claim("owner",identity)
    monkeypatch.setattr("pyweb.persistent_agent_runs.time.time",lambda:12345)
    assert not runs.heartbeat("other",identity)
    assert runs.heartbeat("owner",identity)
    assert runs.get("owner",identity)["updated"]==12345
    assert runs.finish("owner",identity,{"ok":True})
    assert not runs.heartbeat("owner",identity)
    db.engine.dispose()
