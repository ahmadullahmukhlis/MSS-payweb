import pytest
from fastapi import FastAPI
from pyweb.frontend_route_map_export import frontend_routes
@pytest.fixture
def app():
    a=FastAPI()
    a.add_api_route("/x/{id}",lambda:None,methods=["GET","POST"],name="x")
    a.add_api_route("/y",lambda:None,methods=["DELETE"],name="y")
    return a
def test_filter(app): assert frontend_routes(app,names=["x"],methods=["GET"])["x"]["methods"]==["GET"]
def test_unmatched_method(app): assert frontend_routes(app,names=["y"],methods=["GET"])["y"]["methods"]==[]
def test_default(app): assert frontend_routes(app,names=["x"])["x"]["methods"]==["GET","POST"]
def test_generator(app): assert list(frontend_routes(app,names=iter(["y","x"])))==["x","y"]
def test_path(app): assert frontend_routes(app,names=["x"])["x"]["path"]=="/x/{id}"
@pytest.mark.parametrize("names,opts",[("x",{}),(["x","x"],{}),(["x","y"],{"maximum":1}),(["x"],{"methods":"GET"}),(["x"],{"methods":["get"]})])
def test_invalid(app,names,opts):
    with pytest.raises(ValueError): frontend_routes(app,names=names,**opts)
