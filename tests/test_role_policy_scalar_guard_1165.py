import pytest
from pyweb.advanced import RolePolicy

def test_scalar_roles_do_not_grant_character_permissions():
    policy=RolePolicy({"a":["delete"],"admin":["read"]})
    with pytest.raises(TypeError):policy.allows("admin","delete")
    assert not policy.allows(["admin"],"delete")
    assert policy.allows(["admin"],"read")
