import pytest
from pyweb import horizon_worker_history as m
@pytest.fixture
def row():return {'worker':'a'*32,'minutes':60,'attempts':10,'counts':{'done':8,'failed':1,'retried':1},'average_runtime_ms':100.0}

def test_history_validate(row):
    assert m.history_validate(row)==row

def test_history_outcome_rates(row):
    assert m.history_outcome_rates(row)['done']==.8

def test_history_throughput(row):
    assert m.history_throughput(row)==10/60

def test_history_require_success(row):
    with pytest.raises(RuntimeError):m.history_require_success(row)

def test_history_require_runtime(row):
    assert m.history_require_runtime(row,100)==row

def test_history_compare(row):
    assert m.history_compare(row,row)['attempts']==0

def test_history_fleet_summary(row):
    assert m.history_fleet_summary([row])['average_runtime_ms']==100

def test_history_worker_rank(row):
    assert m.history_worker_rank([row])==('a'*32,)

def test_history_batch(row):
    with pytest.raises(PermissionError):m.history_batch(None,'u',['a'*32],lambda *a:False)

def test_inspect_fleet_history(row):
    with pytest.raises(ValueError):m.inspect_fleet_history(None,'u',[],lambda *a:True)
