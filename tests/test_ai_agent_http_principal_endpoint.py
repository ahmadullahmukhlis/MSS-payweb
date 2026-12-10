from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.auth import Auth
from pyweb.database import Database
from pyweb.ai_agent_http_principal_endpoint import agent_router
def test_agent():
    auth=Auth(Database("sqlite://"))
    calls=[]
    class Registry:
        def run(self,user,question):calls.append(user["id"]);return "answer"
    app=FastAPI()
    app.include_router(agent_router(auth,Registry(),lambda u:u["id"]==1))
    app.dependency_overrides[auth.current_user]=lambda:{"id":2}
    c=TestClient(app)
    assert c.post("/ai/agent",json={"question":"test"}).status_code==429
    assert calls==[]
    app.dependency_overrides[auth.current_user]=lambda:{"id":1}
    assert c.post("/ai/agent",json={"question":"test"}).json()=={"answer":"answer"}
    assert calls==[1]
