import time
from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.watchers import Watchers,WatcherEntry
from pyweb.telescope_dashboard import telescope_router
def test_protected_metadata_views(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"diag.db"));WatcherEntry.__table__.create(db.engine)
    watchers=Watchers(db);correlation="a"*32
    with db.transaction() as s:s.add(WatcherEntry(correlation=correlation,kind="query",action="execute",outcome="ok",duration_ms=5,slow=False,status=None,count=1,recorded=int(time.time())))
    app=FastAPI()
    def current(x_user:int=Header(0)):return x_user
    app.include_router(telescope_router(watchers,current,lambda u,a,c:u==1))
    try:
        with TestClient(app) as client:
            assert client.get("/telescope").status_code==403
            h={"X-User":"1"}
            assert client.get("/telescope",headers=h).status_code==200
            assert len(client.get("/telescope/entries?kind=query",headers=h).json()["entries"])==1
            assert len(client.get("/telescope/traces/"+correlation,headers=h).json()["events"])==1
    finally:watchers.close();db.engine.dispose()
