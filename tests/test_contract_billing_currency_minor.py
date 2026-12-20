from pyweb.contract_billing_currency_minor import *

def test_contract_1():
    assert parse_minor('1.230',2)==123

def test_contract_2():
    assert format_minor(-5,2)=='-0.05'

def test_contract_3():
    assert rescale_minor(12,2,3)==120

def test_contract_4():
    assert canonical_amount('001.2',2)=='1.20'

def test_contract_5():
    assert sum_minor(['0.1','0.2'],2)==30
