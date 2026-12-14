from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.queue import Queue,Job
from pyweb.horizon_dashboard import dashboard_router
def test_operator_dashboard_without_payloads():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    queue=Queue(db);queue.register("sample",lambda payload:None)
    queue.dispatch("sample",{"secret":"never-display"})
    app=FastAPI()
    def current(x_user:int=Header(0)):return x_user
    app.include_router(dashboard_router(queue,current,lambda u,a:u==1))
    try:
        with TestClient(app) as c:
            assert c.get("/horizon").status_code==403
            response=c.get("/horizon/metrics",headers={"X-User":"1"})
            assert response.json()["backlog"]["counts"]["pending"]==1
            assert response.headers["cache-control"]=="no-store"
            page=c.get("/horizon",headers={"X-User":"1"})
            assert page.status_code==200 and "never-display" not in page.text
    finally:db.engine.dispose()
