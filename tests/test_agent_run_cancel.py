from pyweb import Database
from pyweb.persistent_agent_runs import AgentRun,AgentRuns
from pyweb.agent_run_cancel import cancel_pending_run
def test_cancel_prevents_claim_and_does_not_interrupt_running_work():
    db=Database("sqlite://");AgentRun.__table__.create(db.engine)
    runs=AgentRuns(db)
    try:
        first=runs.start("alice")
        assert not cancel_pending_run(runs,"bob",first)
        assert cancel_pending_run(runs,"alice",first)
        assert not runs.claim("alice",first)
        assert runs.get("alice",first)["output"]=={"error":"Cancelled before execution"}
        second=runs.start("alice");assert runs.claim("alice",second)
        assert not cancel_pending_run(runs,"alice",second)
        assert runs.finish("alice",second,{"answer":"ok"})
    finally:db.engine.dispose()
