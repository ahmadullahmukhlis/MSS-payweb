import pytest
from pyweb.monitoring_http_slo_report import availability_report
def row(status=200,completed=True): return dict(status=status,completed=completed)

def test_success():
    assert availability_report([row()])['ready']

def test_server_error():
    assert availability_report([row(503)])['server_errors']==1

def test_client_error():
    assert availability_report([row(404)])['successful']==1

def test_incomplete():
    assert availability_report([row(completed=False)])['incomplete']==1

def test_missing_status():
    assert availability_report([row(None)])['incomplete']==1

def test_ratio():
    assert availability_report([row(),row(500)],target=.5)['ready']

def test_empty():
    assert availability_report([])['availability'] is None

def test_bad_status():
    with pytest.raises(ValueError): availability_report([row(999)])

def test_bad_target():
    with pytest.raises(ValueError): availability_report([],target=float('nan'))

def test_budget():
    with pytest.raises(ValueError): availability_report([row(),row()],maximum=1)
