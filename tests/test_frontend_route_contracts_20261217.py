import pytest
from pyweb import frontend_route_map_export as m
from fastapi import FastAPI
def app():
    a=FastAPI()
    @a.get("/users/{uid}",name="user")
    def user(uid:str):return uid
    return a

def test_validate_names():
    with pytest.raises(ValueError):m.validate_names(["a","a"])

def test_checked_routes():
    assert m.checked_routes(app(),["user"])["user"]["path"]=="/users/{uid}"

def test_route_parameters():
    assert m.route_parameters("/a/{id}")==("id",)

def test_route_metadata():
    assert m.route_metadata(app(),["user"])["user"]["parameters"]==("uid",)

def test_route_url():
    assert m.route_url(app(),["user"],"user",{"uid":"a b"})=="/users/a%20b"

def test_routes_for_method():
    assert m.routes_for_method(m.checked_routes(app(),["user"]),"get")==("user",)

def test_route_changes():
    assert m.route_changes({},{"a":{}})["added"]==("a",)

def test_route_json():
    assert '"parameters":["uid"]' in m.route_json(app(),["user"])

def test_route_digest():
    assert len(m.route_digest(app(),["user"]))==64

def test_route_report():
    assert m.route_report(app(),["user"])["parameterized"]==("user",)
