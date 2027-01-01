import pytest
from pyweb.container import Container


class First:
    pass


class Second:
    pass


def test_injection_scope_failure_precedes_factory_calls():
    container = Container()
    calls = []
    container.bind(First, lambda c: calls.append("first") or First())
    container.scoped(Second, lambda c: Second())
    def callback(a: First, b: Second):
        return a, b
    with pytest.raises(RuntimeError, match="active scope"):
        container.call(callback)
    assert calls == []
    with container.scope():
        first, second = container.call(callback)
        assert isinstance(first, First)
        assert second is container.resolve(Second)
    assert calls == ["first"]
