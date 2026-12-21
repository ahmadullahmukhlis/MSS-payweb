from pyweb import deployment_readiness_aggregate_probes as m
import pytest
r={'ready':True,'probes':{'db':{'ready':True,'seconds':0.5,'slow':False,'required':True},'cache':{'ready':False,'seconds':2.0,'slow':True,'required':False}}}

def test_probe_names():
    assert m.probe_names(r)==('db','cache')

def test_probe_required_names():
    assert m.probe_required_names(r)==('db',)

def test_probe_optional_names():
    assert m.probe_optional_names(r)==('cache',)

def test_probe_latency_report():
    assert m.probe_latency_report(r)=={'db':0.5,'cache':2.0}

def test_probe_total_seconds():
    assert m.probe_total_seconds(r)==2.5

def test_probe_slowest():
    assert m.probe_slowest(r)=='cache'

def test_probe_latency_exceeded():
    assert m.probe_latency_exceeded(r,1)==('cache',)

def test_probe_require_latency():
    assert m.probe_require_latency(r,1)

def test_probe_readiness_changes():
    assert m.probe_readiness_changes(r,r)['changed']==()

def test_probe_diagnostics():
    assert m.probe_diagnostics(r)['optional_failures']==1
