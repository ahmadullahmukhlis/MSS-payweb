import pytest
from pyweb.container import Container


class Dependency:
    pass


def test_invalid_injection_does_not_resolve_earlier_factories():
    container = Container()
    calls = []
    def factory(current):
        calls.append("resolved")
        return Dependency()
    container.bind(Dependency, factory)

    def callback(dep: Dependency, missing):
        return dep

    class Target:
        def __init__(self, dep: Dependency, missing):
            self.dep = dep

    with pytest.raises(KeyError):
        container.call(callback)
    with pytest.raises(KeyError):
        container.build(Target)
    assert calls == []
    assert isinstance(container.call(callback, arguments={"missing": 1}), Dependency)
