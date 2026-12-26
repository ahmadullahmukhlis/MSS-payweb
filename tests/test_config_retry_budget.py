import pytest
from fractions import Fraction
from pyweb.config_retry_budget import *
def test_delays():
    assert retry_delays(["1s","2m"])==(1,120)
    with pytest.raises(ValueError): retry_delays([0]*1001)
def test_wait(): assert retry_wait_total([2,3])==5
def test_count(): assert retry_attempt_count([])==1
def test_offsets(): assert retry_offsets([2,3])==(0,2,5)
def test_completion(): assert retry_completion([2,3],1)==8
def test_fits(): assert not retry_fits([2,3],1,7)
def test_remaining(): assert retry_remaining([2,3],1,10)==2
def test_prefix():
    assert retry_admitted_prefix([2,3],1,4)==2
    assert retry_admitted_prefix([],2,1)==0
def test_utilization():
    assert retry_utilization([2],1,8)==Fraction(1,2)
    with pytest.raises(ValueError): retry_utilization([],1,0)
def test_report(): assert retry_budget_report([2],1,3)=={"attempts":2,"completion":4,"fits":False,"remaining":0,"admitted":1}
