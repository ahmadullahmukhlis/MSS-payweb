import pytest
from pyweb import authorization_policy_composition as p
def yes(*a,**k): return True
def no(*a,**k): return False
def test_deny(): assert p.deny_policy(1) is False
def test_auth(): assert p.authenticated_policy(0) and not p.authenticated_policy(None)
def test_not(): assert p.policy_not(no)(1) and not p.policy_not(no)(None)
def test_all(): assert not p.policy_all(yes,no)(1)
def test_any(): assert p.policy_any(yes,no)(1)
def test_decisions(): assert p.policy_decisions({"a":yes,"b":no},1)=={"a":True,"b":False}
def test_require():
    assert p.policy_require(yes,1)==1
    with pytest.raises(PermissionError): p.policy_require(no,1)
def test_when(): assert p.policy_when(yes,yes)(1) and not p.policy_when(no,yes)(1)
def test_attribute(): assert p.attribute_policy(lambda u:u["role"],"admin")({"role":"admin"})
def test_guard():
    assert p.policy_guard(yes,lambda user:user+1)(1)==2
    with pytest.raises(PermissionError): p.policy_guard(no,lambda user:pytest.fail("called"))(1)
