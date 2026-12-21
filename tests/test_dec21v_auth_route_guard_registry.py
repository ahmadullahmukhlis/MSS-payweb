import pytest
from pyweb.auth_guards import AuthManager,CallbackGuard,Principal
from pyweb.auth_route_guard_registry import GuardProfiles
from starlette.requests import Request
def registry():
    m=AuthManager();m.register("api",CallbackGuard(lambda r:Principal(1,{"role":"admin"})));m.register("web",CallbackGuard(lambda r:None))
    return GuardProfiles(m,{"both":["api","web"],"guest":["web"]})
R=Request({"type":"http","headers":[]})
def test_principal(): assert registry().principal("both")(R).id==1
def test_identity(): assert registry().identity_dependency("both")(R)==1
def test_attr(): assert registry().attribute_dependency("both","role","admin")(R) is not None
def test_select(): assert registry().select(["guest"]).names()==("guest",)
def test_require(): assert registry().require_profiles(["both"])==("both",)
def test_order(): assert registry().guard_order("both")=={"api":0,"web":1}
def test_changes():
    r=registry();assert r.profile_changes(r.with_profile("new",["api"]))["added"]==("new",)
def test_guard():
    with pytest.raises(ValueError): registry().require_guard("guest","api")
def test_restrict(): assert registry().restrict("both",["web"]).guards("both")==("web",)
def test_routes(): assert registry().route_dependencies({"dashboard":{"profile":"both","mode":"required"}})["dashboard"].dependency(R)["id"]==1
