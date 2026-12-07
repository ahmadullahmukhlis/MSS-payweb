import pytest
from pyweb.retry_scheduling import *

def test_fixed_delay():
    assert fixed_delay(3,2,10)==2

def test_linear_delay():
    assert linear_delay(3,2,10)==6

def test_exponential_delay():
    assert exponential_delay(4,2,10)==10

def test_fibonacci_delay():
    assert fibonacci_delay(5,2,100)==10

def test_full_jitter():
    assert 0<=full_jitter(10,random.Random(1))<=10

def test_equal_jitter():
    assert 5<=equal_jitter(10,random.Random(1))<=10

def test_retry_delays():
    assert retry_delays(linear_delay,3,2,10)==[2,4,6]

def test_total_delay():
    assert total_delay([1,2])==3

def test_within_budget():
    assert within_budget([1,2],3)

def test_remaining_budget():
    assert remaining_budget(4,3)==0

def test_retryable_status():
    assert retryable_status(503) and not retryable_status(403)

def test_retry_after_seconds():
    assert retry_after_seconds('15')==15
