import pytest
from pyweb.inertia_starter import install,mount_inertia
from fastapi import FastAPI
from fastapi.testclient import TestClient
@pytest.mark.parametrize("kind",["react","vue","svelte"])
def test_starter_navigation_hook(tmp_path,kind):
    root=install(tmp_path,kind)
    entry=root/"src"/("app.jsx" if kind=="react" else "app.js")
    assert "router.on('navigate'" in entry.read_text()
    assert (root/"src/page-head.mjs").is_file()
def test_demo_metadata(tmp_path):
    (tmp_path/"app.js").write_text("")
    app=FastAPI();assert mount_inertia(app,tmp_path)
    with TestClient(app) as c:
        assert "<title>About PyWeb</title>" in c.get("/inertia/about").text
        assert c.get("/inertia/about",headers={"X-Inertia":"true"}).json()["props"]["pageHead"]["title"]=="About PyWeb"
