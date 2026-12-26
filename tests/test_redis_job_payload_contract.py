import json
from unittest.mock import Mock
import pytest
from pyweb.redis_job_queue import RedisQueue

TOKEN="b"*64
ID="a"*32
def setup(monkeypatch,**options):
    c=Mock();q=RedisQueue(c,**options)
    q.register("mail",lambda *a:None)
    monkeypatch.setattr("pyweb.redis_job_queue.secrets.token_hex",lambda n:TOKEN if n==32 else ID)
    c.eval.return_value=1
    return c,q

def reservation(c,**options):
    row={"name":"mail","payload":'{"x":1}',"state":"running","attempts":1,"maximum":3,
         "token":TOKEN,"until_ms":1000,**options}
    c.eval.return_value=[ID.encode(),json.dumps(row).encode()]

def test_canonical_dispatch(monkeypatch):
    c,q=setup(monkeypatch)
    q.dispatch("mail",{"b":2,"a":1})
    assert c.eval.call_args.args[-3]=='{"a":1,"b":2}'

def test_strict_non_json_inputs(monkeypatch):
    c,q=setup(monkeypatch)
    for value in ({1:"x"},("x",),float("inf")):
        with pytest.raises(ValueError):q.dispatch("mail",value)
    c.eval.assert_not_called()

def test_cyclic_payload(monkeypatch):
    c,q=setup(monkeypatch)
    value=[];value.append(value)
    with pytest.raises(ValueError):q.dispatch("mail",value)
    c.eval.assert_not_called()

def test_valid_reservation(monkeypatch):
    c,q=setup(monkeypatch);reservation(c)
    job=q.claim()
    assert job.id==ID and job.payload=={"x":1} and job.attempt==1

def test_wrong_lease_token(monkeypatch):
    c,q=setup(monkeypatch);reservation(c,token="c"*64)
    with pytest.raises(RuntimeError,match="Invalid reserved job"):q.claim()

def test_bad_state(monkeypatch):
    c,q=setup(monkeypatch);reservation(c,state="pending")
    with pytest.raises(RuntimeError):q.claim()

def test_invalid_attempts(monkeypatch):
    c,q=setup(monkeypatch)
    for attempt in (True,0,4):
        reservation(c,attempts=attempt)
        with pytest.raises(RuntimeError):q.claim()

def test_duplicate_payload_keys(monkeypatch):
    c,q=setup(monkeypatch);reservation(c,payload='{"x":1,"x":2}')
    with pytest.raises(RuntimeError):q.claim()

def test_payload_budget(monkeypatch):
    c,q=setup(monkeypatch,max_bytes=3);reservation(c,payload='"long"')
    with pytest.raises(RuntimeError):q.claim()

def test_invalid_response_shape(monkeypatch):
    c,q=setup(monkeypatch)
    for value in (True,[],[ID],["bad",b"{}"]):
        c.eval.return_value=value
        with pytest.raises(RuntimeError):q.claim()
