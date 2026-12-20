from pathlib import Path
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.auth import Auth, User, Token
from pyweb.database import Database
from pyweb.live_components import Instance
from pyweb.livewire_starter import install
from pyweb.accounts import AccountState
from pyweb.scaffold import new_project


def test_starter_installs_logo_and_preserves_existing_project(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    root=new_project("demo")
    original=(root/"main.py").read_text()
    install(root)
    assert (root/"main.py").read_text().startswith(original)
    assert (root/"public/livewire-starter/mss-logo.png").read_bytes().startswith(b"\x89PNG")
    with pytest.raises(ValueError):
        install(root)
    assert (root/"main.py").read_text().count("mount_livewire_starter(app, auth, db)")==1


def test_starter_auth_and_live_counter(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    root=new_project("demo")
    install(root)
    import runpy
    module=runpy.run_path(str(root/"app/livewire_starter.py"))
    db=Database("sqlite:///"+str(tmp_path/"test.sqlite"))
    for model in (User,Token,AccountState,Instance):
        model.__table__.create(db.engine,checkfirst=True)
    app=FastAPI()
    auth=Auth(db,secure_cookies=False)
    app.include_router(auth.router,prefix="/api")
    module["mount"](app,auth,db)
    client=TestClient(app)
    assert client.get("/livewire").status_code==200
    assert client.get("/livewire-assets/mss-logo.png").headers["content-type"]=="image/png"
    assert client.post("/live-components/mss_counter/mount",json={}).status_code==401
    credentials={"email":"demo@example.com","password":"example-password-123"}
    response=client.post("/api/auth/register",json=credentials)
    assert response.status_code==201
    headers={"Authorization":"Bearer "+response.json()["access_token"]}
    view=client.post("/live-components/mss_counter/mount",headers=headers,json={}).json()
    changed=client.post("/live-components/mss_counter/"+view["instance"],headers=headers,json={"version":view["version"],"action":"increment","patch":{},"data":{}})
    assert changed.status_code==200
    assert '<p class="count">1</p>' in changed.json()["html"]
    assert client.post("/api/auth/logout",headers=headers).status_code==204
    assert client.get("/api/auth/me",headers=headers).status_code==401
