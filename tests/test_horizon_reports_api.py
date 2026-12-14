from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.queue import Queue,Job
from pyweb.queue_history import QueueAttempt
from pyweb.horizon_reports_api import reports_router
def test_scoped_reports(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"queue.db"))
    for model in (Job,QueueAttempt):model.__table__.create(db.engine)
    q=Queue(db);q.register("mail",lambda p:None);q.register("private",lambda p:None)
    app=FastAPI()
    def current(x_user:int=Header(0)):return x_user
    app.include_router(reports_router(q,current,lambda u,a,k:u==1 and k!="private"))
    try:
        q.dispatch("mail",{"secret":1})
        with TestClient(app) as c:
            assert c.get("/horizon/reports/backlog?names=mail").status_code==403
            h={"x-user":"1"}
            r=c.get("/horizon/reports/backlog?names=mail",headers=h)
            assert r.status_code==200 and r.json()[0]["pending"]==1 and "secret" not in r.text
            assert r.headers["cache-control"]=="private, no-store"
            assert c.get("/horizon/reports/backlog?names=mail&names=private",headers=h).status_code==403
            assert c.get("/horizon/reports/workers/"+("a"*32),headers=h).json()["attempts"]==0
            assert c.get("/horizon/reports/expired-leases?names=mail",headers=h).json()["jobs"]==[]
    finally:db.engine.dispose()
