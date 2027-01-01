import pytest
from pyweb.container import Container


class Dependency:
    pass


class Target:
    def __init__(self, dep: Dependency, missing: str):
        self.dep = dep
        self.missing = missing


def test_autowire_checks_missing_binding_before_factory_call():
    container = Container()
    calls = []
    def factory(current):
        calls.append("called")
        return Dependency()
    container.bind(Dependency, factory)
    container.autowire(Target)
    with pytest.raises(KeyError):
        container.resolve(Target)
    assert calls == []
    container.instance(str, "provided")
    result = container.resolve(Target)
    assert isinstance(result.dep, Dependency)
    assert result.missing == "provided"
    assert calls == ["called"]
