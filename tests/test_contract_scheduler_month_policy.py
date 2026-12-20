from pyweb.contract_scheduler_month_policy import *
from datetime import date

def test_contract_1():
    assert month_start(date(2024,2,15))==date(2024,2,1)

def test_contract_2():
    assert month_end(date(2024,2,15))==date(2024,2,29)

def test_contract_3():
    assert month_days(date(2025,2,1))==28

def test_contract_4():
    assert month_elapsed(date(2024,2,15))==14

def test_contract_5():
    assert month_remaining(date(2024,2,15))==14
