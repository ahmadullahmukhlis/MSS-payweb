from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.core import Router
from pyweb.services import Views

def test_fixed_view_route(tmp_path):
    (tmp_path/"home.html").write_text("<h1>{{ title }}</h1>")
    router=Router()
    data={"title":"<Hello>"}
    router.view("/",Views(tmp_path),"home.html",name="home",context=data)
    data["title"]="changed"
    app=FastAPI()
    app.include_router(router)
    response=TestClient(app).get("/")
    assert response.status_code==200
    assert response.text=="<h1>&lt;Hello&gt;</h1>"
    assert str(app.url_path_for("home"))=="/"
