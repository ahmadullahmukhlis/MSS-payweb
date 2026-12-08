from fastapi.testclient import TestClient
from pyweb.core import Application,Router
from pyweb.core_router_nested_resources import nested_resource
class Controller:
    def show(self,project_id:int,id:int):return {"parent":project_id,"child":id}
def test_nested():
    router=Router()
    nested_resource(router,"/projects/tasks",Controller(),parent_parameter="project_id",name="projects.tasks",only=["show"])
    app=Application(router)
    assert TestClient(app).get("/projects/2/tasks/3").json()=={"parent":2,"child":3}
