from pyweb.contract_scheduler_weekday_policy import *

def test_contract_1():
    assert is_weekday(date(2026,12,18))

def test_contract_2():
    assert next_weekday(date(2026,12,18))==date(2026,12,21)

def test_contract_3():
    assert previous_weekday(date(2026,12,21))==date(2026,12,18)

def test_contract_4():
    assert weekday_count(date(2026,12,18),date(2026,12,22))==2

def test_contract_5():
    assert advance_weekdays(date(2026,12,18),2)==date(2026,12,22)
