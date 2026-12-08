from fastapi.testclient import TestClient
from pyweb.core import Application,Router
from pyweb.core_router_head_response import register_head
def test_head():
    router=Router()
    register_head(router,"/object",lambda request:{"size":12,"media_type":"text/plain"},name="object.head")
    response=TestClient(Application(router)).head("/object")
    assert response.status_code==200
    assert response.headers["content-length"]=="12"
    assert response.content==b""
