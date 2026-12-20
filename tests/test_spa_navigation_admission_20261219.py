import pytest
from pyweb import frontend_spa_fallback_route as m
from fastapi import FastAPI
from fastapi.testclient import TestClient

def test_validate_prefix():
    with pytest.raises(ValueError):m.validate_prefix("/app/")

def test_validate_shell():
    with pytest.raises(ValueError):m.validate_shell("abc",max_bytes=1)

def test_validate_reserved():
    assert m.validate_reserved(["/api","/api"])==("/api",)

def test_navigation_path():
    with pytest.raises(ValueError):m.navigation_path("assets/app.js")

def test_navigation_allowed():
    assert not m.navigation_allowed("api/users",["/api"])

def test_accepts_html():
    assert not m.accepts_html("text/html;q=0, application/json")

def test_shell_response():
    assert m.shell_response("<html></html>",private=True).headers["cache-control"]=="no-store"

def test_strict_spa_router():
    a=FastAPI();a.include_router(m.strict_spa_router("<html>OK</html>"));c=TestClient(a);assert c.get("/app/home",headers={"Accept":"text/html"}).status_code==200 and c.get("/app/api/users",headers={"Accept":"text/html"}).status_code==404

def test_navigation_report():
    assert m.navigation_report(["home","assets/app.js"])["allowed"]==("home",)

def test_install_spa():
    a=FastAPI();m.install_spa(a,"<html>OK</html>")
    with pytest.raises(ValueError):m.install_spa(a,"<html>OK</html>")
