import pytest
from pyweb import Database
from pyweb.queue import Queue,Job
from pyweb.persistent_agent_runs import AgentRuns,AgentRun
from pyweb.agent_kit_queue import enqueue_run,agent_job

def test_worker_rejects_blank_and_invalid_owner_without_claim():
    db=Database("sqlite://")
    for model in (Job,AgentRun):model.__table__.create(db.engine)
    runs=AgentRuns(db);queue=Queue(db);queue.register("agent",lambda p:None)
    try:
        with pytest.raises(PermissionError):
            enqueue_run(runs,queue,"agent",{"id":2**63},"hello",lambda u:True)
        identity=runs.start("1")
        def unexpected(*a):pytest.fail("Resolver must not run")
        handler=agent_job(runs,object(),unexpected,lambda u:True)
        for owner,question in [("1","  "),(str(2**63),"hi")]:
            with pytest.raises(ValueError):handler({"owner":owner,"id":identity,"question":question})
        assert runs.get("1",identity)["state"]=="pending"
    finally:db.engine.dispose()
