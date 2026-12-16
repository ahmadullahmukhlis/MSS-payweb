import pytest
from pyweb.core import Router

def test_invalid_resource_paths_do_not_register_routes():
    class Controller:
        def index(self):return []
    router=Router()
    for path in (None,"//items","/a/../items","/items?x=1","/items#x","/items\n"):
        with pytest.raises(ValueError):router.resource(path,Controller(),only=["index"])
    assert not router.routes
    router.resource("/api/items",Controller(),only=["index"])
    assert len(router.routes)==1
