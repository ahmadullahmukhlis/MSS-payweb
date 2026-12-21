import pytest
from pyweb.queue_job_dependency_graph import JobGraphRun
def run():return JobGraphRun({"a":[],"b":["a"]})
def test_states():assert run().states()=={"a":"ready","b":"waiting"}
def test_candidates():assert run().candidates(1)==("a",)
def test_start():
    r=run()
    with pytest.raises(ValueError):r.start("b")
    r.start("a");assert r.states()["a"]=="running"
def test_complete():
    r=run();r.start("a");r.complete("a");assert r.candidates(1)==("b",)
def test_fail():
    r=run();r.start("a");r.fail("a");assert r.states()["b"]=="blocked"
def test_retry():
    r=run();r.start("a");r.fail("a");r.retry("a");assert r.states()["a"]=="ready"
def test_checkpoint():
    r=run();r.start("a");assert r.checkpoint()["running"]==["a"]
def test_restore():
    r=run();r.start("a");assert JobGraphRun.restore(r.checkpoint()).states()==r.states()
def test_report():assert run().report()["completed"]==0
def test_execute():
    r=run();h={"a":lambda:1,"b":lambda:2};assert r.execute_ready(h)=={"a":1};assert r.execute_ready(h)=={"b":2};assert r.report()["successful"]
