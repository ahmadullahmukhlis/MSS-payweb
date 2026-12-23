import pytest
from pyweb import horizon_worker_selection as m
@pytest.fixture
def report():return {'workers':[{'id':'a'*32,'state':'idle','pause_requested':False,'last_seen':100,'expires':200},{'id':'b'*32,'state':'running','pause_requested':True,'last_seen':90,'expires':200}], 'missing':['c'*32]}

def test_selection_validate(report):
    assert m.selection_validate(report)==report

def test_selection_counts(report):
    assert m.selection_counts(report)=={'idle':1,'running':1}

def test_selection_available(report):
    assert m.selection_available(report)==('a'*32,)

def test_selection_paused(report):
    assert m.selection_paused(report)==('b'*32,)

def test_selection_require_complete(report):
    with pytest.raises(LookupError):m.selection_require_complete(report)

def test_selection_require_capacity(report):
    with pytest.raises(RuntimeError):m.selection_require_capacity(report,2)

def test_selection_heartbeat_ages(report):
    assert m.selection_heartbeat_ages(report,now=120)['b'*32]==30

def test_selection_expiring(report):
    assert m.selection_expiring(report,now=180)==('a'*32,'b'*32)

def test_selection_report(report):
    assert m.selection_report(report)['missing']==1

def test_inspect_selection_capacity(report):
    with pytest.raises(TypeError):m.inspect_selection_capacity(None,None,[],None,minimum=1)
