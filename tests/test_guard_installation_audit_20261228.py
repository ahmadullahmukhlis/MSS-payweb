import pytest
from fastapi import FastAPI,Depends
from pyweb.auth_guards import AuthManager,CallbackGuard
from pyweb import auth_route_guard_registry as m

def profiles():
    manager=AuthManager().register("api",CallbackGuard(lambda _:None)).register("web",CallbackGuard(lambda _:None))
    return m.GuardProfiles(manager,{"api":["api"],"web":["web"]})

def test_profiles_are_snapshot():
    p=profiles()
    with pytest.raises(TypeError):p.profiles["api"]=("web",)
    p.catalog()["api"]=("web",)
    assert p.guards("api")==("api",)

def test_invalid_selection_and_stale_guard():
    p=profiles()
    with pytest.raises(ValueError):p.select([[]])
    with pytest.raises(ValueError):p.restrict("api",["api","api"])
    p.manager.unregister("web")
    with pytest.raises(ValueError):p.dependency("web",mode="guest")

def test_installation_reports_missing_and_wrong_mode():
    app=FastAPI();p=profiles()
    app.add_api_route("/a",lambda:None,methods=["GET"])
    app.add_api_route("/b",lambda:None,methods=["GET"],dependencies=[Depends(p.dependency("api",mode="optional"))])
    policy={k:{"profile":"api","mode":"required"} for k in ("GET /a","GET /b")}
    assert m.guard_route_installation_report(app,p,policy)=={"missing":("GET /a",),"mismatched":("GET /b",),"installed":()}
    with pytest.raises(RuntimeError):m.guard_route_require_installed(app,p,policy)

def test_correct_guard_installed():
    app=FastAPI();p=profiles()
    app.add_api_route("/a",lambda:None,methods=["POST"],dependencies=[Depends(p.dependency("api"))])
    assert m.guard_route_require_installed(app,p,{"POST /a":{"profile":"api","mode":"required"}})["installed"]==("POST /a",)

def test_exemptions_cannot_mask_declared_policy():
    app=FastAPI();p=profiles()
    app.add_api_route("/a",lambda:None,methods=["GET"])
    with pytest.raises(ValueError):m.guard_route_coverage(app,p,{"GET /a":{"profile":"api","mode":"required"}},exempt=["GET /a"])
    with pytest.raises(ValueError):m.guard_route_policy(p,{1:{}})
