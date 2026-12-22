import pytest
from fastapi import FastAPI
from pyweb.frontend_route_map_export import *
app=FastAPI()
@app.get("/users/{uid}",name="user")
def user(uid:str):return uid
R=route_metadata(app,["user"])
def test_pairs():assert route_query_pairs({"x":[1,2]})==[("x","1"),("x","2")]
def test_url():assert route_query_url(app,["user"],"user",{"uid":"a"},{"q":"x y"})=="/users/a?q=x+y"
def test_methods():
    with pytest.raises(ValueError):route_require_methods(R,{"user":["POST"]})
def test_compat():assert route_compatibility(R,{})["removed"]==("user",)
def test_gate():assert not any(route_require_compatible(R,R).values())
def test_prefix():assert route_prefix_inventory(R,"/users")==R
def test_params():assert route_parameter_inventory(R)["user"]==("uid",)
def test_inventory():assert route_method_inventory(R)=={"GET":("user",)}
def test_unique():
    with pytest.raises(ValueError):route_require_unique_paths({**R,"copy":R["user"]})
def test_release():assert len(route_release_contract(app,["user"],R,{"user":["GET"]})["digest"])==64
