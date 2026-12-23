from pyweb.retry_scheduling import *

def test_quadratic_delay():
    assert quadratic_delay(3,2,20)==18

def test_geometric_delay():
    assert geometric_delay(3,2,100,factor=3)==18

def test_decorrelated_delay():
    assert decorrelated_delay(0,2,10)==2

def test_capped_schedule():
    assert capped_schedule([1,5],3)==(1,3)

def test_schedule_with_minimum():
    assert schedule_with_minimum([1,5],3)==(3,5)

def test_schedule_scale():
    assert schedule_scale([1,2],3)==(3,6)

def test_retry_execution_budget():
    assert retry_execution_budget([1,2],5,2)=={"attempts":2,"delays":(1,)}

def test_retry_after_or_strategy():
    assert retry_after_or_strategy("3",__import__("datetime").datetime.now(__import__("datetime").timezone.utc),fixed_delay,1,1,5)==3

def test_retryable_method_status():
    assert not retryable_method_status("POST",503) and retryable_method_status("POST",503,idempotency_key=True)

def test_retry_budget_report():
    assert retry_budget_report([1,3],2)=={"accepted":(1,),"rejected":(3,),"remaining":1,"total":4}
