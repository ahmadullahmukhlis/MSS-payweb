import pytest
from pyweb.security_authorization_policy_composition import all_policies,any_policy
def test_composition():
    owner=lambda user,obj:user==obj
    active=lambda user,obj:user>0
    assert all_policies(owner,active)(1,1)
    assert not all_policies(owner,active)(0,0)
    assert not any_policy(lambda *a:1,lambda *a:None)(1,2)
    with pytest.raises(ValueError):all_policies()
