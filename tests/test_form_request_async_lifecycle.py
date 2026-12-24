import asyncio
import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.form_request_async import AsyncFormRequest

def form(**options):
    return AsyncFormRequest({"name":"required|string"},**{"authorize":lambda *a:True,**options})

def client(contract,action=None):
    app=FastAPI()
    dep=contract.dependency(lambda:1) if action is None else contract.action_dependency(lambda:1,action)
    @app.post("/")
    async def endpoint(values=Depends(dep)):return values
    return TestClient(app)

def test_async_authorization_and_prepare():
    async def policy(user,request):return user==1
    async def prepare(data):return {"name":data["name"].strip()}
    assert client(form(authorize=policy,prepare=prepare)).post("/",json={"name":" a "}).json()=={"name":"a"}

def test_authorize_before_body():
    assert client(form(authorize=lambda *a:1)).post("/",content=b"bad").status_code==403

def test_backend_error_private():
    async def policy(*a):raise RuntimeError("private")
    response=client(form(authorize=policy)).post("/",json={"name":"a"})
    assert response.status_code==503 and "private" not in response.text

def test_strict_duplicate_json():
    assert client(form()).post("/",content=b'{"name":"a","name":"b"}',headers={"Content-Type":"application/json"}).status_code==400

def test_unsupported_encoding():
    assert client(form()).post("/",json={"name":"a"},headers={"Content-Encoding":"gzip"}).status_code==415

def test_intake_budget():
    assert client(form(max_bytes=5)).post("/",json={"name":"long"}).status_code==413

def test_async_cross_rule():
    async def rule(data):return "Name unavailable."
    response=client(form(rules={"name":rule})).post("/",json={"name":"a"})
    assert response.status_code==422 and response.json()["detail"]["errors"]=={"name":["Name unavailable."]}

def test_rule_mutation_isolated():
    def rule(data):data["name"]="changed"
    assert asyncio.run(form(rules={"name":rule}).validate_async({"name":"a"}))=={"name":"a"}

def test_action_after_validation():
    calls=[]
    async def action(user,values):calls.append(values);return values
    c=client(form(),action)
    assert c.post("/",json={}).status_code==422 and not calls
    assert c.post("/",json={"name":"a"}).status_code==200 and len(calls)==1

def test_batch_results_and_limits():
    async def run():
        f=form()
        rows=await f.batch_results_async([{"name":"a"},{}])
        assert [r["valid"] for r in rows]==[True,False]
        with pytest.raises(ValueError):await f.batch_results_async([{},{}],maximum=1)
    asyncio.run(run())
