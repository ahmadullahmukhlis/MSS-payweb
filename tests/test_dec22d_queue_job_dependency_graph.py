import pytest
from pyweb.queue_job_dependency_graph import *
def run():
    r=JobGraphRun({"a":[],"b":["a"]});r.start("a");return r
def test_checkpoint():assert recovery_checkpoint(run())["running"]==["a"]
def test_abandoned():assert recovery_abandoned(run())==("a",)
def test_mark():assert recovery_mark_abandoned(run()).states()["a"]=="failed"
def test_candidates():assert recovery_retry_candidates(recovery_mark_abandoned(run()),["a"])==("a",)
def test_retry():assert recovery_retry(recovery_mark_abandoned(run()),["a"]).states()["a"]=="ready"
def test_plan():assert recovery_plan(run(),["a"],1)["dispatch"]==("a",)
def test_graph():
    with pytest.raises(ValueError):recovery_require_graph(run(),{"a":[]})
def test_digest():assert len(recovery_checkpoint_digest(run()))==64
def test_cas():
    with pytest.raises(RuntimeError):recovery_compare_exchange(run(),"bad",[],1)
def test_save():assert recovery_save(run(),["a"],1,lambda *_:True)["dispatch"]==("a",)
