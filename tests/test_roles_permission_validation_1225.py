import pytest
from pyweb.advanced import RolePolicy

def test_role_policy_rejects_scalar_permission_strings():
    with pytest.raises(ValueError):RolePolicy({"admin":"read"})
    with pytest.raises(ValueError):RolePolicy({"admin":[""]})
    with pytest.raises(TypeError):RolePolicy([])
    policy=RolePolicy({"admin":["read"]})
    assert policy.allows(["admin"],"read")
    assert not policy.allows(["admin"],"r")
