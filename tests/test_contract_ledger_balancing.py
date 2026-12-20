from pyweb.contract_ledger_balancing import *

def test_contract_1():
    assert debit_total([('debit',5),('credit',2)])==5

def test_contract_2():
    assert credit_total([('debit',5),('credit',2)])==2

def test_contract_3():
    assert ledger_difference([('debit',5),('credit',2)])==3

def test_contract_4():
    assert ledger_balanced([('debit',5),('credit',5)])

def test_contract_5():
    assert balancing_entry([('debit',5),('credit',2)])==('credit',3)
