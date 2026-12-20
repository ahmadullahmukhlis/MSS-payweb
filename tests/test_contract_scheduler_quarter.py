from pyweb.contract_scheduler_quarter import *
from datetime import date

def test_contract_1():
    assert quarter_number(date(2026,12,1))==4

def test_contract_2():
    assert quarter_start(date(2026,5,2))==date(2026,4,1)

def test_contract_3():
    assert quarter_end(date(2024,2,1))==date(2024,3,31)

def test_contract_4():
    assert quarter_elapsed(date(2026,4,2))==1

def test_contract_5():
    assert quarter_remaining(date(2026,6,29))==1
