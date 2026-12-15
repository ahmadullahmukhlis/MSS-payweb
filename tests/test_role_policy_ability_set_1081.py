import pytest
from pyweb.advanced import RolePolicy

def test_role_permissions_union():
    policy=RolePolicy({"reader":["read"],"editor":["write"]})
    assert policy.abilities(["reader","editor","unknown"])==frozenset({"read","write"})
    assert policy.allows_all(iter(["reader","editor"]),["read","write"])
    assert not policy.allows_all(["reader"],[])
    assert not policy.allows_all(["reader"],["read","write"])
    assert policy.allows_any(["reader"],["read","write"])
    assert not policy.allows_any(["unknown"],["read"])
    with pytest.raises(TypeError):policy.abilities("reader")
