import pytest
from pyweb.core import Router

def test_resource_selection_preflight():
    class Controller:
        def index(self):return []
    router=Router()
    for only in ("index",[["index"]],["index","unknown"]):
        with pytest.raises(ValueError):router.resource("/items",Controller(),only=only)
    assert router.routes==[]
    router.resource("/items",Controller(),only=["index"])
    assert len(router.routes)==1
