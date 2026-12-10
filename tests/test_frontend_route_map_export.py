import pytest
from pyweb.core import Application,Router
from pyweb.frontend_route_map_export import frontend_routes
def test_routes():
    router=Router()
    @router.get("/items/{id}",name="items.show")
    def show(id:int):return {"id":id}
    app=Application(router)
    assert frontend_routes(app,names=["items.show"])=={"items.show":{"path":"/items/{id}","methods":["GET"]}}
    with pytest.raises(ValueError):frontend_routes(app,names=["unknown"])
