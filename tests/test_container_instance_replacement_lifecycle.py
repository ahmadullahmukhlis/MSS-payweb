import pytest
from pyweb.container import Container

@pytest.mark.parametrize("lifetime", ["transient", "singleton", "scoped"])
def test_explicit_instance_replaces_factory(lifetime):
    container = Container()
    container.bind("service", lambda _: object(), singleton=lifetime == "singleton", scoped=lifetime == "scoped")
    with container.scope():
        original = container.resolve("service")
        replacement = object()
        container.instance("service", replacement)
        assert container.resolve("service") is replacement
        assert original is not replacement
        assert container.lifetime("service") == "instance"
        assert container.scope_keys() == ()
        assert container.forget_instance("service")
        assert not container.bound("service")
        with pytest.raises(KeyError):
            container.resolve("service")

def test_rebinding_instance_restores_factory_and_preserves_tags():
    container = Container()
    container.singleton("service", lambda _: "old")
    container.tag(["service"], "services")
    container.instance("service", "new")
    assert container.tagged("services") == ("new",)
    container.scoped("service", lambda _: "scoped")
    with container.scope():
        assert container.tagged("services") == ("scoped",)
    assert container.lifetime("service") == "scoped"
