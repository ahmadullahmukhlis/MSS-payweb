import pytest
from pyweb.cloud import Workload
from pyweb import cloud_scaling as m
@pytest.fixture
def w():return Workload('app','app@sha256:'+'a'*64,'secret')

def test_scaling_policy(w):
    assert m.scaling_policy()['minimum']==2

def test_scaling_capacity(w):
    assert m.scaling_capacity()=={'headroom':8,'disruptions':1}

def test_scaling_recommendation(w):
    assert m.scaling_recommendation(4,140)==8

def test_scaling_changes(w):
    assert m.scaling_changes({}, {'maximum':12})=={'maximum':(10,12)}

def test_scaling_stabilization(w):
    assert m.scaling_stabilization(w,seconds=600)[2]['spec']['behavior']['scaleDown']['stabilizationWindowSeconds']==600

def test_scaling_namespace(w):
    assert all(x['metadata']['namespace']=='prod' for x in m.scaling_namespace(w,'prod'))

def test_scaling_digest(w):
    assert len(m.scaling_digest(w))==64

def test_scaling_confirm(w):
    with pytest.raises(ValueError):m.scaling_confirm(w,'bad')

def test_scaling_target_report(w):
    assert m.scaling_target_report(w,4,140)['delta']==4

def test_scaling_require_availability(w):
    with pytest.raises(RuntimeError):m.scaling_require_availability(2,2)
