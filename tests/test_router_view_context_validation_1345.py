import pytest
from pyweb.core import Router
from pyweb.services import Views

def test_view_route_reserved_context(tmp_path):
    router=Router()
    with pytest.raises(ValueError):router.view("/",Views(tmp_path),"home.html",context={"name":"title"})
    assert not router.routes
