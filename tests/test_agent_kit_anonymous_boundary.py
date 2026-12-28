from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.agent_kit import agent_kit_router
import pytest

@pytest.mark.parametrize("user",[None,{},{"id":False},{"id":0},{"id":"1"}])
def test_anonymous_requests_never_touch_run_service(user):
    auth=SimpleNamespace(current_user=lambda:user)
    def deny(*args):raise AssertionError("Admission must not run")
    class Untouchable:
        def __getattr__(self,name):
            raise AssertionError("Run service accessed before authentication")
    app=FastAPI();app.include_router(agent_kit_router(auth,Untouchable(),Untouchable(),deny))
    identity="a"*32
    with TestClient(app) as c:
        for method,path,kwargs in [("POST","/agent-kit/runs",{"json":{"question":"hello"}}),("GET","/agent-kit/runs",{}),("GET","/agent-kit/runs/summary",{}),("GET","/agent-kit/runs/"+identity,{}),("POST","/agent-kit/runs/"+identity+"/cancel",{}),("DELETE","/agent-kit/runs/"+identity,{})]:
            response=c.request(method,path,**kwargs)
            assert response.status_code==401 and response.headers['Cache-Control']=='no-store'
