from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.health_registry import HealthChecks
def sample(): return HealthChecks().register('database',lambda:True).register('metrics',lambda:False,critical=False)
def test_register(): assert sample().has('database')
def test_has(): assert not sample().has('missing')
def test_names(): assert sample().names()==('database','metrics')
def test_forget():
    r=sample();assert r.forget('metrics') and not r.has('metrics')
def test_catalog(): assert sample().catalog()['metrics']=={'critical':False}
def test_run(): assert sample().run(['metrics'])=={'metrics':{'ok':False,'critical':False}}
def test_ready(): assert sample().ready()
def test_response():
    r=sample().register('required',lambda:False)
    response=r.response()
    assert response.status_code==503 and response.body==b'{"status":"unavailable"}'
def test_router():
    app=FastAPI();app.include_router(sample().router())
    response=TestClient(app).get('/health/ready')
    assert response.status_code==200 and response.json()=={'status':'ok'}
def test_clear():
    r=sample();assert r.clear()==2 and r.names()==()
