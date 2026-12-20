from pyweb.contract_invoice_aging import *
from datetime import date

def test_contract_1():
    assert overdue_days(date(2026,1,1),date(2026,1,3))==2

def test_contract_2():
    assert is_overdue(date(2026,1,1),date(2026,1,2))

def test_contract_3():
    assert days_until_due(date(2026,1,3),date(2026,1,1))==2

def test_contract_4():
    assert aging_bucket(date(2026,1,1),date(2026,2,1))=='31-60'

def test_contract_5():
    assert overdue_balance(100,30,date(2026,1,1),date(2026,1,2))==70
