from pyweb import database_connection_health as m
from sqlalchemy import create_engine
from types import SimpleNamespace
import pytest
good={'ready':True,'elapsed_ms':2.0}
bad={'ready':False,'elapsed_ms':None}

def test_readiness_validate_report():
    assert m.readiness_validate_report(good)==good

def test_readiness_inventory():
    assert m.readiness_inventory({'a':good})=={'a':good}

def test_readiness_probe_fleet():
    assert _probe()['a']['ready']

def test_readiness_failures():
    assert m.readiness_failures({'a':good,'b':bad})==('b',)

def test_readiness_require_fleet():
    assert m.readiness_require_fleet({'a':good})=={'a':good}

def test_readiness_latency_budget():
    assert m.readiness_latency_budget({'a':good,'b':bad},1)==('a','b')

def test_readiness_fleet_report():
    assert m.readiness_fleet_report({'a':good,'b':bad})['peak_ms']==2

def test_readiness_transitions():
    assert m.readiness_transitions({'a':good},{'a':bad})['regressed']==('a',)

def test_readiness_require_quorum():
    assert m.readiness_require_quorum({'a':good,'b':bad},1)==('a',)

def test_readiness_gate():
    assert _gate()==('a',)

def _probe():
    engine=create_engine('sqlite://')
    try: return m.readiness_probe_fleet({'a':SimpleNamespace(engine=engine)})
    finally: engine.dispose()
def _gate():
    engine=create_engine('sqlite://')
    try: return m.readiness_gate({'a':SimpleNamespace(engine=engine)},lambda ready:ready)
    finally: engine.dispose()
def test_quorum_failure():
    with pytest.raises(RuntimeError): m.readiness_require_quorum({'a':bad},1)
