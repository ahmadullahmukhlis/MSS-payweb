import pytest
from pyweb import inertia_route_redirect_adapter as m
from fastapi import FastAPI
from starlette.requests import Request
from pyweb.inertia import Inertia
def request(method="POST"):
    app=FastAPI()
    @app.get("/users/{uid}",name="user")
    def user(uid:str):return uid
    return Request({"type":"http","method":method,"path":"/home","query_string":b"","headers":[(b"x-inertia",b"true")],"app":app})

def test_validate_route_name():
    with pytest.raises(ValueError):m.validate_route_name("a\n")

def test_validate_parameters():
    with pytest.raises(ValueError):m.validate_parameters({"uid":"../x"})

def test_named_target():
    assert m.named_target(request(),"user",{"uid":"a"})=="/users/a"

def test_query_pairs():
    assert m.query_pairs([("page",2)])==(("page","2"),)

def test_target_with_query():
    assert m.target_with_query("/users",[("q","a b")])=="/users?q=a+b"

def test_named_query_target():
    assert m.named_query_target(request(),"user",{"uid":"a"},query=[("page",2)])=="/users/a?page=2"

def test_redirect_checked():
    assert m.redirect_checked(Inertia(),request(),"user",{"uid":"a"}).status_code==303

def test_location_named():
    assert m.location_named(Inertia(),request(),"user",{"uid":"a"}).headers["x-inertia-location"]=="/users/a"

def test_redirect_allowed():
    with pytest.raises(PermissionError):m.redirect_allowed(Inertia(),request(),"user",{"uid":"a"},allowed=[])

def test_redirect_report():
    assert m.redirect_report(m.redirect_checked(Inertia(),request(),"user",{"uid":"a"}))["target"]=="/users/a"
