from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel
from pyweb.reactive import Components
from pyweb.reactive_component_route_origin import protected_router
class Input(BaseModel):value:int
def test_origin():
    c=Components(lambda u,n:True)
    c.register("Demo","ok",lambda u:{},{"save":(Input,lambda u,d:None)})
    app=FastAPI()
    app.include_router(protected_router(c,lambda:1,origin="https://example.org"))
    client=TestClient(app)
    data={"action":"save","data":{"value":1}}
    assert client.post("/components/Demo",json=data).status_code==403
    assert client.post("/components/Demo",json=data,headers={"Origin":"https://example.org"}).status_code==200
