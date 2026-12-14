import json,pytest
from types import SimpleNamespace
from pyweb import Database
from pyweb.queue import Queue,Job
from pyweb.persistent_agent_runs import AgentRuns,AgentRun
from pyweb.agent_kit_queue import enqueue_run,agent_job

def test_enqueue_is_atomic_and_worker_rechecks_owner():
    db=Database("sqlite://");Job.__table__.create(db.engine);AgentRun.__table__.create(db.engine)
    queue=Queue(db);runs=AgentRuns(db);calls=[]
    registry=SimpleNamespace(run=lambda user,q:calls.append(q) or "answer")
    handler=agent_job(runs,registry,lambda uid:{"id":uid},lambda u:u["id"]==1)
    queue.register("agent",handler)
    try:
        with pytest.raises(ValueError):enqueue_run(runs,queue,"missing",{"id":1},"hello",lambda u:True)
        with db.transaction() as s:assert s.query(AgentRun).count()==0
        identity=enqueue_run(runs,queue,"agent",{"id":1},"hello",lambda u:True)
        with db.transaction() as s:payload=json.loads(s.query(Job).one().payload)
        assert runs.get("1",identity)["state"]=="pending"
        handler(payload);handler(payload)
        assert calls==["hello"] and runs.get("1",identity)["output"]=={"answer":"answer"}
        denied=enqueue_run(runs,queue,"agent",{"id":2},"private",lambda u:True)
        handler({"id":denied,"owner":"2","question":"private"})
        assert runs.get("2",denied)["state"]=="failed" and calls==["hello"]
    finally:db.engine.dispose()
