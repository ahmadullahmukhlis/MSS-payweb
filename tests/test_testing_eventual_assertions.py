import pytest
from pyweb.testing_eventual_assertions import eventually

def test_retries():
    now=[0]
    calls=[]
    def assertion():
        calls.append(1)
        assert len(calls)>=3
        return "ok"
    def sleep(duration):now[0]+=duration
    assert eventually(assertion,clock=lambda:now[0],sleep=sleep)=="ok"
    assert len(calls)==3

def test_error():
    def fail():raise AssertionError("original")
    with pytest.raises(AssertionError,match="original"):eventually(fail,timeout=0)
