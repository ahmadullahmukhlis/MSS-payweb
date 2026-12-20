from pyweb.contract_billing_tax_lines import *

def test_contract_1():
    assert line_tax(100,1500)==15

def test_contract_2():
    assert line_gross(100,1500)==115

def test_contract_3():
    assert invoice_net([(100,1500),(200,0)])==300

def test_contract_4():
    assert invoice_tax([(100,1500),(200,0)])==15

def test_contract_5():
    assert invoice_totals([(100,1500)])=={'net':100,'tax':15,'gross':115}
