from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.agent_kit import agent_kit_router
def test_anonymous_requests_never_touch_run_service():
    auth=SimpleNamespace(current_user=lambda:None)
    def deny(*args):raise AssertionError("Admission must not run")
    app=FastAPI();app.include_router(agent_kit_router(auth,object(),object(),deny))
    identity="a"*32
    with TestClient(app) as c:
        for method,path,kwargs in [("POST","/agent-kit/runs",{"json":{"question":"hello"}}),("GET","/agent-kit/runs",{}),("GET","/agent-kit/runs/"+identity,{}),("POST","/agent-kit/runs/"+identity+"/cancel",{}),("DELETE","/agent-kit/runs/"+identity,{})]:
            assert c.request(method,path,**kwargs).status_code==401
