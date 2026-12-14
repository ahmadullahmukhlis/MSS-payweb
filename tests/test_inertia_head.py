import pytest
from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.inertia_head import HeadInertia,PageHead

def test_full_page_only_and_safe_metadata():
    app=FastAPI()
    calls=[]
    def head(request,component):
        calls.append(component)
        return PageHead("<script>bad</script>",'a"b',("/assets/vendor.js",))
    inertia=HeadInertia(head=head)
    @app.get("/")
    def home(request:Request):return inertia.render(request,"Home",{"name":"demo"})
    with TestClient(app) as client:
        html=client.get("/")
        assert "&lt;script&gt;bad&lt;/script&gt;" in html.text
        assert 'rel="modulepreload"' in html.text
        assert int(html.headers["content-length"])==len(html.content)
        assert client.get("/",headers={"X-Inertia":"true"}).json()["component"]=="Home"
        assert calls==["Home"]
    with pytest.raises(ValueError):PageHead(module_preloads=("//evil.example",)).render()
