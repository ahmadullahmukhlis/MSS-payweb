import pytest
from pyweb.container import Container


def test_resolution_inventory_cannot_change_during_factory_callback():
    container=Container()
    keys=["first","second"]
    def factory(current):
        keys[:]=["unknown"]
        return 1
    container.bind("first",factory)
    container.instance("second",2)
    assert container.resolve_many(keys)=={"first":1,"second":2}
    assert keys==["unknown"]
    with pytest.raises(KeyError):
        container.resolve_many(["first","missing"])
