import pytest
from pyweb.testing_eventual_assertions import eventually
def fail():raise AssertionError('original')

def test_success():
    assert eventually(lambda:7)==7

def test_zero():
    with pytest.raises(AssertionError,match='original'):eventually(fail,timeout=0)

def test_stalled():
    calls=[]
    def assertion():calls.append(1);fail()
    with pytest.raises(AssertionError):eventually(assertion,timeout=1,interval=.5,clock=lambda:0,sleep=lambda _:None)
    assert len(calls)==3

def test_regression():
    times=iter([2,1])
    with pytest.raises(ValueError):eventually(fail,clock=lambda:next(times),sleep=lambda _:None)

def test_invalid_clock():
    with pytest.raises(ValueError):eventually(fail,clock=lambda:float('nan'))

def test_unexpected_exception():
    with pytest.raises(RuntimeError):eventually(lambda:(_ for _ in ()).throw(RuntimeError()))

def test_boolean_timeout():
    with pytest.raises(ValueError):eventually(fail,timeout=True)

def test_tiny_interval():
    with pytest.raises(ValueError):eventually(fail,interval=1e-12)

def test_deadline():
    times=iter([0,2])
    with pytest.raises(AssertionError):eventually(fail,timeout=1,clock=lambda:next(times),sleep=lambda _:pytest.fail('sleep'))

def test_retry_success():
    calls=[]
    def a():
        calls.append(1)
        assert len(calls)==2
        return 'ok'
    assert eventually(a,clock=lambda:0,sleep=lambda _:None)=='ok'
