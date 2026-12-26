import argparse,json
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from pyweb.redis_job_queue import RedisQueue
from pyweb.cli_redis_queue import configure_redis_queue,run_redis_queue

A="a"*32
def parse(*args):
    p=argparse.ArgumentParser()
    configure_redis_queue(p.add_subparsers(dest="command",required=True))
    return p.parse_args(args)

@pytest.fixture
def setup(tmp_path,capsys):
    c=Mock();q=RedisQueue(c);q.register("mail",lambda *a:None)
    app=SimpleNamespace(redis_queue=q)
    def run(command,rows=None,*options):
        args=["queue:redis-"+command,*options]
        if rows is not None:
            f=tmp_path/"plan.json";f.write_text(json.dumps(rows))
            args+=["--payload-file",str(f)]
        code=run_redis_queue(app,parse(*args))
        return code,json.loads(capsys.readouterr().out)
    return c,run

def test_batch_preview(setup):
    c,run=setup;c.eval.return_value=[1]
    code,result=run("batch-dispatch",[{"key":"one","name":"mail"}])
    assert code==0 and result["preview"] and result["summary"]["created"]==1
    assert c.eval.call_args.args[4]=="preview"

def test_batch_apply(setup):
    c,run=setup;c.eval.return_value=[2]
    code,result=run("batch-dispatch",[{"key":"one","name":"mail"}],"--yes")
    assert code==0 and not result["preview"] and result["summary"]["replayed"]==1

def test_batch_conflict(setup):
    c,run=setup;c.eval.return_value=[0]
    assert run("batch-dispatch",[{"key":"one","name":"mail"}])==(1,{"conflict":True})

def test_invalid_plan_fields(setup):
    c,run=setup
    with pytest.raises(ValueError):run("batch-dispatch",[{"key":"one","name":"mail","extra":True}])
    c.eval.assert_not_called()

def test_inventory(setup):
    c,run=setup;c.eval.return_value=[1000,1,[A,"mail","pending",0,3,500]]
    code,result=run("inventory")
    assert code==0 and result["items"][0]["due"] and "payload" not in result["items"][0]

def test_status(setup):
    c,run=setup;c.eval.return_value=[100]
    assert run("schedule-status",None,A)==(0,{"items":{A:100}})

def test_schedule_apply(setup):
    c,run=setup;c.eval.return_value=1
    rows=[{"id":A,"expected_ms":100,"available_ms":200}]
    _,review=run("schedule-plan",rows)
    assert run("schedule-plan",rows,"--yes","--digest",review["digest"])==(0,{"changed":True})

def test_transition_apply_conflict(setup):
    c,run=setup;c.eval.return_value=1
    rows=[{"id":A,"action":"cancel","expected_attempt":0}]
    _,review=run("transition-plan",rows)
    c.eval.return_value=0
    assert run("transition-plan",rows,"--yes","--digest",review["digest"])==(1,{"changed":False})

def test_confirmation_required(setup):
    c,run=setup
    rows=[{"id":A,"action":"cancel","expected_attempt":0}]
    with pytest.raises(ValueError):run("transition-plan",rows,"--yes")
    c.eval.assert_not_called()

def test_review_conflict(setup):
    c,run=setup;c.eval.return_value=0
    code,result=run("schedule-plan",[{"id":A,"expected_ms":100,"available_ms":200}])
    assert code==1 and not result["ready"]
