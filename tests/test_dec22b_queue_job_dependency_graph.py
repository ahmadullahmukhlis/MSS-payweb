import pytest
from pyweb.queue_job_dependency_graph import *
def run():return JobGraphRun({"a":[],"b":["a"]})
def test_digest():assert len(graph_checkpoint_digest(run()))==64
def test_envelope():assert "checkpoint" in graph_checkpoint_envelope(run())
def test_verify():
    e=graph_checkpoint_envelope(run());e["digest"]="0"*64
    with pytest.raises(ValueError):graph_checkpoint_verified(e)
def test_recover():
    r=run();r.start("a");clone,ids=graph_recover_interrupted(r,confirmed=True);assert clone.states()["a"]=="failed" and ids==("a",) and r.states()["a"]=="running"
def test_selection():
    with pytest.raises(ValueError):graph_retry_selection(run(),["a"])
def test_retry():
    r=run();r.start("a");r.fail("a");assert graph_retry_many(r,["a"],actor=1,authorize=lambda *_:True)==("a",)
def test_changes():
    a,b=run(),run();b.start("a");assert graph_checkpoint_changes(a,b)["a"]["current"]=="running"
def test_cas():assert graph_checkpoint_cas(run(),lambda old,new:old=="a","a")
def test_handlers():assert tuple(graph_ready_handlers(run(),{"a":str,"b":str},1))==("a",)
def test_run():assert graph_run_until_idle(run(),{"a":lambda:1,"b":lambda:2})["report"]["successful"]
