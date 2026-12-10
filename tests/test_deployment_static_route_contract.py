import pytest
from pyweb.core import Application,Router
from pyweb.deployment_static_route_contract import RouteContract
def test_contract():
    router=Router()
    @router.get("/ready")
    def ready():return {"ok":True}
    app=Application(router)
    assert RouteContract([("GET","/ready")]).verify(app)
    with pytest.raises(RuntimeError):RouteContract([("POST","/ready")]).verify(app)
