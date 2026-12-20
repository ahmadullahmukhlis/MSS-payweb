import pytest
from pyweb.scheduler_callback_isolation import run_callbacks,Outcome
def fail():raise ValueError('job')
def observer(*a):raise RuntimeError('observer')

def test_success():
    assert run_callbacks({'a':lambda:None})==[Outcome('a',True)]

def test_failure():
    assert run_callbacks({'a':fail})==[Outcome('a',False,'ValueError')]

def test_continues():
    assert run_callbacks({'a':fail,'b':lambda:None})[-1].succeeded

def test_observer():
    seen=[];run_callbacks({'a':fail},on_failure=lambda n,e:seen.append((n,type(e))))
    assert seen==[('a',ValueError)]

def test_legacy():
    with pytest.raises(RuntimeError):run_callbacks({'a':fail},on_failure=observer)

def test_isolated():
    assert run_callbacks({'a':fail,'b':lambda:None},on_failure=observer,isolate_observer=True)==[Outcome('a',False,'ValueError','RuntimeError'),Outcome('b',True)]

def test_empty():
    assert run_callbacks({})==[]

def test_invalid_name():
    with pytest.raises(ValueError):run_callbacks({'':lambda:None})

def test_invalid_observer():
    with pytest.raises(ValueError):run_callbacks({},on_failure=1)

def test_invalid_flag():
    with pytest.raises(ValueError):run_callbacks({},isolate_observer=1)
