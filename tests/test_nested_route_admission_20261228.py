import pytest
from fastapi import FastAPI,APIRouter,Depends,HTTPException
from fastapi.testclient import TestClient
from pyweb import core_router_nested_resources as m

class Controller:
    def index(self,parent:int):return {"parent":parent}
    def show(self,parent:int,id:int):return {"id":id}

def install(router,**kw):
    return m.nested_resource(router,"/projects/tasks",Controller(),parent_parameter="parent",name="tasks",only=["index","show"],**kw)

def test_prefix_collision_and_parameter_alias():
    router=APIRouter(prefix="/api")
    router.add_api_route("/projects/{other:str}/tasks",lambda:None,methods=["GET"])
    with pytest.raises(ValueError):install(router)
    assert len(router.routes)==1

def test_action_and_name_validation():
    for names in ([[]],[],["show","show"]):
        with pytest.raises(ValueError):m.nested_resource_actions(Controller(),only=names)
    with pytest.raises(ValueError):m.nested_resource_plan("/projects/tasks",Controller(),parent_parameter="parent",name="bad name",only=["show"])

def test_common_and_action_dependencies():
    def deny():raise HTTPException(403,"Denied")
    router=APIRouter()
    install(router,dependencies=[Depends(lambda:None)],action_dependencies={"show":[Depends(deny)]})
    app=FastAPI();app.include_router(router);client=TestClient(app)
    assert client.get("/projects/1/tasks").status_code==200
    assert client.get("/projects/1/tasks/2").status_code==403

def test_invalid_dependency_preflight():
    router=APIRouter()
    for deps in ({"destroy":[]},{"show":[object()]}):
        with pytest.raises(ValueError):install(router,action_dependencies=deps)
        assert not router.routes

def test_registration_rolls_back_on_second_failure():
    class Broken(APIRouter):
        def add_api_route(self,*args,**kwargs):
            if self.routes:raise RuntimeError("failed")
            return super().add_api_route(*args,**kwargs)
    router=Broken()
    with pytest.raises(RuntimeError):install(router)
    assert not router.routes
