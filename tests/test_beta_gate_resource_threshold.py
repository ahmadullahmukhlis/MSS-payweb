import pytest
from pyweb.services import Gate


def test_resource_threshold():
    gate = Gate()
    calls = []
    def check(user, resource):
        calls.append(resource)
        return resource <= user
    gate.define("read", check)
    assert gate.allows_resource_threshold("read", 2, [1, 3, 2], minimum=2)
    assert calls == [1, 3, 2]
    assert not gate.allows_resource_threshold("read", 2, [1, 3, 2], minimum=3)
    with pytest.raises(ValueError):
        gate.allows_resource_threshold("read", 2, [1], minimum=0)
    assert not gate.allows_resource_threshold("unknown", 2, [1], minimum=1)
