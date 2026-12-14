from pyweb import Database
from pyweb.persistent_agent_runs import AgentRun,AgentRuns
from pyweb.agent_run_inventory import run_page,delete_run
def test_owner_scope_and_active_retention():
    db=Database("sqlite://");AgentRun.__table__.create(db.engine)
    runs=AgentRuns(db)
    try:
        a=runs.start("alice");b=runs.start("bob")
        assert runs.claim("alice",a)
        assert not delete_run(runs,"alice",a)
        assert runs.finish("alice",a,{"answer":"secret"})
        assert run_page(runs,"alice",state="completed")["runs"][0]["id"]==a
        assert "secret" not in str(run_page(runs,"alice"))
        assert not delete_run(runs,"bob",a)
        assert delete_run(runs,"alice",a)
        assert runs.get("bob",b) is not None
    finally:db.engine.dispose()
