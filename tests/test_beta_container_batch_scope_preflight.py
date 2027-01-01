import pytest
from pyweb.container import Container


def test_batch_scope_validation_precedes_factory_invocation():
    container = Container()
    calls = []
    container.bind("first", lambda current: calls.append("first"))
    container.scoped("second", lambda current: object())
    with pytest.raises(RuntimeError, match="active scope"):
        container.resolve_many(["first", "second"])
    assert calls == []
    with container.scope():
        result = container.resolve_many(["first", "second"])
        assert result["second"] is container.resolve("second")
    assert calls == ["first"]
