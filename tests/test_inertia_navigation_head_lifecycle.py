import json
from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.inertia_head import PageHead
from pyweb.inertia_navigation_head import NavigationHead,layered_head_callback


def setup():
    calls=[]
    def defaults(request):
        calls.append(request.url.path)
        return PageHead(title="Default",description="Site",module_preloads=("/base.js",))
    head=layered_head_callback(defaults,{"Home":PageHead(title="<Home>",module_preloads=("/home.js",))})
    adapter=NavigationHead(version="2",head=head)
    app=FastAPI()
    @app.get("/")
    def page(request:Request):
        return adapter.render(request,"Home",{"count":1})
    return TestClient(app),calls


def test_version_mismatch_and_duplicate_headers_do_not_resolve():
    client,calls=setup()
    response=client.get("/",headers={"X-Inertia":"true","X-Inertia-Version":"1"})
    assert response.status_code==409 and calls==[]
    response=client.get("/",headers=[("X-Inertia","true"),("X-Inertia","true")])
    assert response.status_code==400 and calls==[]


def test_full_response_and_partial_navigation():
    client,calls=setup()
    response=client.get("/")
    assert "<title>&lt;Home&gt;</title>" in response.text
    assert "/base.js" in response.text and "/home.js" in response.text
    assert response.headers["content-length"]==str(len(response.content))
    assert calls==["/"]
    response=client.get("/",headers={"X-Inertia":"true","X-Inertia-Version":"2",
        "X-Inertia-Partial-Component":"Home","X-Inertia-Partial-Data":"count"})
    assert response.json()["props"]=={"count":1,"pageHead":{"title":"<Home>","description":"Site"}}
    assert calls==["/","/"]


def test_defaults_do_not_mutate():
    default=PageHead(title="Default",module_preloads=("/base.js",))
    cb=layered_head_callback(default,{"A":PageHead(title="A",module_preloads=("/a.js",))})
    assert cb(None,"A").module_preloads==("/base.js","/a.js")
    assert cb(None,"B")==default
    assert default.module_preloads==("/base.js",)
