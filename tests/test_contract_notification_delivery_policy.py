from pyweb.contract_notification_delivery_policy import *

def test_contract_1():
    assert delivery_succeeded(204)

def test_contract_2():
    assert delivery_retryable(429)

def test_contract_3():
    assert delivery_permanent_failure(400)

def test_contract_4():
    assert delivery_outcome(503)=='retry'

def test_contract_5():
    assert retry_statuses([200,429,400,503])==(429,503)
