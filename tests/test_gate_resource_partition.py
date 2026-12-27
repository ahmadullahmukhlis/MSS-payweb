import pytest
from pyweb.services import Gate

def test_partition_resources():
    gate = Gate()
    calls = []
    def policy(user, resource):
        calls.append(resource)
        return resource % 2 == user
    gate.define("read", policy)
    assert gate.partition_resources("read", 0, [1, 2, 3, 4]) == {"allowed": (2,4), "denied": (1,3)}
    assert calls == [1,2,3,4]

def test_unknown_ability_denies():
    assert Gate().partition_resources("missing", None, [1,2]) == {"allowed": (), "denied": (1,2)}

@pytest.mark.parametrize("resources", [None, "abc", list(range(101))])
def test_invalid_resources(resources):
    with pytest.raises(ValueError):
        Gate().partition_resources("read", None, resources)
