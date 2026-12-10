from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.auth import Auth
from pyweb.database import Database
from pyweb.ai_rag_http_collection_endpoint import rag_router
def test_query():
    auth=Auth(Database("sqlite://"))
    class Service:
        def answer(self,user,collection,question,limit):
            if collection!="owned":raise PermissionError()
            return {"answer":"ok","sources":[]}
    app=FastAPI()
    app.include_router(rag_router(auth,Service(),lambda u,c:True))
    app.dependency_overrides[auth.current_user]=lambda:{"id":1}
    c=TestClient(app)
    assert c.post("/ai/collections/other/query",json={"question":"test"}).status_code==404
    response=c.post("/ai/collections/owned/query",json={"question":"test"})
    assert response.json()["answer"]=="ok"
    assert response.headers["cache-control"]=="no-store"
