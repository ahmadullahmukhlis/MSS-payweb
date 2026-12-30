import pytest
from pyweb.container import Container


def test_dependency_selection_rejects_unhashable_keys_before_resolution():
    container=Container()
    calls=[]
    container.bind("first",lambda current:calls.append(1))
    for helper in (container.resolve_many,container.resolve_optional_many,container.unbind_many,container.missing_keys):
        with pytest.raises(ValueError,match="Invalid dependency selection"):
            helper(["first",[]])
        assert container.bound("first")
        assert calls==[]
    container.instance(("tenant",1),7)
    assert container.resolve_many([("tenant",1)])=={("tenant",1):7}
