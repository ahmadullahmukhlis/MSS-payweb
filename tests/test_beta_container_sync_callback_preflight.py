import pytest
from pyweb.container import Container


class Dependency:
    pass


def test_sync_call_rejects_async_before_resolving():
    container = Container()
    calls = []
    container.bind(Dependency, lambda c: calls.append(True) or Dependency())
    async def callback(dep: Dependency):
        return dep
    with pytest.raises(TypeError, match="synchronous callback"):
        container.call(callback)
    assert calls == []
