import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from sqlalchemy import text, update
from pyweb import Database, Model
from pyweb.request_diagnostics import Diagnostics, RequestEntry, RequestDiagnosticsMiddleware, prune


@pytest.fixture
def setup(tmp_path):
    db=Database('sqlite:///'+str(tmp_path/'diagnostics.db'))
    RequestEntry.__table__.create(db.engine)
    diag=Diagnostics(db)
    app=FastAPI();app.add_middleware(RequestDiagnosticsMiddleware,diagnostics=diag)
    @app.post('/orders/{order_id}')
    def order(order_id:str,data:dict):
        with db.transaction() as s:
            s.execute(text('SELECT :value'),{'value':data['private']})
        return {'ok':True}
    @app.get('/fail')
    def fail():raise RuntimeError('private-exception')
    @app.get('/operations/status')
    def status():return {'ok':True}
    yield db,diag,app
    diag.close();db.engine.dispose()


def test_privacy_and_query_count(setup):
    db,d,app=setup
    with TestClient(app) as c:
        r=c.post('/orders/private-id?token=private-query',json={'private':'private-value'},headers={'Authorization':'Bearer private-token'})
        assert r.status_code==200
        assert c.get('/private-unknown').status_code==404
        assert c.get('/operations/status').status_code==200
    entries=d.listing()['entries']
    assert len(entries)==2 and entries[0]['route']=='<unmatched>'
    assert entries[1]['route']=='/orders/{order_id}' and entries[1]['queries']==1
    assert entries[1]['method']=='POST' and entries[1]['status']==200 and not entries[1]['incomplete']
    assert 'private-' not in str(entries)
    assert d.current.get() is None


def test_exception_preserved_and_write_failure(setup,monkeypatch):
    db,d,app=setup
    with TestClient(app,raise_server_exceptions=False) as c:
        assert c.get('/fail').status_code==500
        entry=d.listing()['entries'][0]
        assert entry['status']==500 and entry['incomplete'] and 'private-exception' not in str(entry)
        def fail(**data):raise RuntimeError('private-storage-error')
        monkeypatch.setattr(d,'record',fail)
        assert c.post('/orders/1',json={'private':'x'}).status_code==200
    assert len(d.listing()['entries'])==1


def test_filters_and_retention(setup):
    db,d,app=setup
    with TestClient(app) as c:
        for _ in range(3):c.post('/orders/1',json={'private':'x'})
        c.get('/unknown')
    first=d.listing(limit=2);second=d.listing(before=first['next_before'],limit=2)
    assert len(first['entries'])==len(second['entries'])==2 and second['next_before'] is None
    assert len(d.listing(status=404)['entries'])==1
    assert not d.listing(slow_ms=3600000)['entries']
    with db.transaction() as s:s.execute(update(RequestEntry).where(RequestEntry.id==1).values(recorded=0))
    assert prune(db,1)==1 and len(d.listing()['entries'])==3
    with pytest.raises(ValueError):d.listing(limit=101)
    with pytest.raises(ValueError):prune(db,0)


def test_concurrent_request_isolation(setup):
    from concurrent.futures import ThreadPoolExecutor
    db,d,app=setup
    with TestClient(app) as c, ThreadPoolExecutor(max_workers=4) as pool:
        assert all(r.status_code==200 for r in pool.map(lambda i:c.post('/orders/'+str(i),json={'private':'x'}),range(8)))
    rows=d.listing()['entries']
    assert len(rows)==8 and len({row['request_id'] for row in rows})==8
    assert all(row['queries']==1 for row in rows)


def test_operator_api(setup):
    from pyweb.auth import Auth
    from pyweb.queue import Queue
    from pyweb.advanced import Metrics
    from pyweb.operations import operator_router
    db,d,_=setup
    auth=Auth(db);Model.metadata.create_all(db.engine)
    app=FastAPI();app.include_router(auth.router)
    app.include_router(operator_router(auth,Queue(db),Metrics(),[1],diagnostics=d))
    d.record(request_id='a'*32,route='/orders/{id}',method='GET',status=200,duration_ms=10,queries=2,incomplete=False,recorded=1)
    with TestClient(app) as c:
        def token(email):return {'Authorization':'Bearer '+c.post('/auth/register',json={'email':email,'password':'long-test-password'}).json()['access_token']}
        a=token('admin@example.org');b=token('user@example.org');url='/operations/requests'
        assert c.get(url).status_code==401 and c.get(url,headers=b).status_code==403
        r=c.get(url,headers=a);assert r.status_code==200 and r.headers['cache-control']=='no-store'
        assert r.json()['entries'][0]['queries']==2
        assert c.get(url+'?status=404',headers=a).json()['entries']==[]
        assert c.get(url+'?limit=101',headers=a).status_code==422


def test_internal_sqlite_begin_excluded_but_user_queries_counted(setup):
    from sqlalchemy.exc import OperationalError
    db,d,app=setup
    @app.get("/query-policy")
    def query_policy():
        with db.transaction() as session:
            session.execute(text("SELECT 1").execution_options(_pyweb_internal_sqlite_begin=True))
            # An application-issued transaction command must still be counted.
            with pytest.raises(OperationalError):
                session.execute(text("BEGIN"))
        return {"ok":True}
    with TestClient(app) as client:
        assert client.get("/query-policy").status_code==200
    entry=d.listing()["entries"][0]
    assert entry["route"]=="/query-policy" and entry["queries"]==2
