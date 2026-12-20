import pytest
from pyweb.security_authorization_policy_composition import all_policies as allp,any_policy as anyp
def yes(*a,**kw):return True
def no(*a,**kw):return False
def fail(*a,**kw):raise RuntimeError('policy')

def test_contract_1():
    assert allp(yes,yes)()

def test_contract_2():
    assert not allp(yes,no)()

def test_contract_3():
    assert anyp(no,yes)()

def test_contract_4():
    assert not anyp(no,no)()

def test_contract_5():
    assert not allp(lambda:1)()

def test_contract_6():
    assert allp(no,fail)() is False and anyp(yes,fail)() is True

def test_contract_7():
    with pytest.raises(RuntimeError):allp(fail)()

def test_contract_8():
    assert not anyp(fail,yes,fail_closed=True)()

def test_contract_9():
    assert not allp(yes,fail,fail_closed=True)()

def test_contract_10():
    with pytest.raises(ValueError):allp(*([yes]*101))
