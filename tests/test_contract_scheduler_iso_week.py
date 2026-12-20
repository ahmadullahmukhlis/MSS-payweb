from pyweb.contract_scheduler_iso_week import *
from datetime import date

def test_contract_1():
    assert iso_week_key(date(2027,1,1))==(2026,53)

def test_contract_2():
    assert week_start(date(2026,12,20))==date(2026,12,14)

def test_contract_3():
    assert week_end(date(2026,12,14))==date(2026,12,20)

def test_contract_4():
    assert same_iso_week(date(2026,12,14),date(2026,12,20))

def test_contract_5():
    assert len(week_dates(date(2026,12,20)))==7
