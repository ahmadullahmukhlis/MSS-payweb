import pytest
from pyweb.event_testing import EventRecorder

def test_contract_1():
    r=EventRecorder(limit=1);r.record('a')
    with pytest.raises(RuntimeError):r.record('b')
    assert r.names()==['a']

def test_contract_2():
    r=EventRecorder(limit=1);r.record('a');r.clear();r.record('b');assert r.names()==['b']

def test_contract_3():
    r=EventRecorder(copy_payload=True);p={'x':[]};r.record('a',p);p['x'].append(1);assert r.payloads('a')==[{'x':[]}]

def test_contract_4():
    r=EventRecorder(copy_payload=True);r.record('a',[]);r.all()[0].payload.append(1);assert r.payloads('a')==[[]]

def test_contract_5():
    r=EventRecorder();r.record('a');r.record('b');r.assert_sequence('a','b')

def test_contract_6():
    r=EventRecorder();r.record('a');r.record('b')
    with pytest.raises(AssertionError):r.assert_sequence('b')

def test_contract_7():
    r=EventRecorder(clock=lambda:42);r.record('a');assert r.all()[0].timestamp==42

def test_contract_8():
    r=EventRecorder(clock=lambda:float('nan'))
    with pytest.raises(ValueError):r.record('a')
    assert r.all()==()

def test_contract_9():
    with pytest.raises(ValueError):EventRecorder(limit=True)

def test_contract_10():
    with pytest.raises(ValueError):EventRecorder(copy_payload=1)
