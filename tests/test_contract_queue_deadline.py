from pyweb.contract_queue_deadline import *
from datetime import date

def test_contract_1():
    assert job_deadline(10,20)==30

def test_contract_2():
    assert deadline_remaining(10,30)==20

def test_contract_3():
    assert deadline_expired(30,30)

def test_contract_4():
    assert not retry_fits(20,30,10)

def test_contract_5():
    assert deadline_lateness(40,30)==10
