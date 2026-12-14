from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.inertia_head import PageHead
from pyweb.inertia_navigation_head import NavigationHead
def test_navigation_metadata_on_partial_reload():
    calls=[];app=FastAPI()
    def head(req,name):calls.append(name);return PageHead(title="<Safe>",description="Example")
    inertia=NavigationHead(head=head)
    @app.get("/")
    def page(request:Request):return inertia.render(request,"Home",{"value":1})
    with TestClient(app) as c:
        response=c.get("/")
        assert "&lt;Safe&gt;" in response.text
        response=c.get("/",headers={"X-Inertia":"true","X-Inertia-Partial-Component":"Home","X-Inertia-Partial-Data":"value"})
        assert response.json()["props"]["pageHead"]["title"]=="<Safe>"
    assert calls==["Home","Home"]
