import pytest
from unittest.mock import Mock
from pyweb.http_retry_policy import RetryPolicy
def run(policy,method='GET',header=''):
    a=Mock(status_code=503,headers={'Retry-After':header});b=Mock(status_code=200);wait=Mock();send=Mock(side_effect=[a,b]);result=policy.execute(method,send,wait=wait)
    return a,b,wait,send,result

def test_default_retry():
    a,b,w,s,r=run(RetryPolicy());assert r is b and s.call_count==2

def test_close_before_retry():
    a,b,w,s,r=run(RetryPolicy());a.close.assert_called_once()

def test_unsafe_method():
    a,b,w,s,r=run(RetryPolicy(),'POST');assert r is a and s.call_count==1

def test_header_opt_in():
    a,b,w,s,r=run(RetryPolicy(respect_retry_after=True),header='2');w.assert_called_once_with(2)

def test_header_capped():
    a,b,w,s,r=run(RetryPolicy(respect_retry_after=True),header='999');w.assert_called_once_with(5)

def test_invalid_header():
    a,b,w,s,r=run(RetryPolicy(respect_retry_after=True),header='bad');w.assert_called_once_with(.25)

def test_attempt_bound():
    with pytest.raises(ValueError): RetryPolicy(attempts=21)

def test_finite_delay():
    with pytest.raises(ValueError): RetryPolicy(delay=float('nan'))

def test_status_validation():
    with pytest.raises(ValueError): RetryPolicy(statuses={200})

def test_method_validation():
    with pytest.raises(ValueError): RetryPolicy(methods={'get'})
