from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.http_json_body_strict import strict_json

def test_strict():
    app=FastAPI()
    @app.post("/")
    async def endpoint(request:Request):return await strict_json(request,max_bytes=32)
    c=TestClient(app)
    assert c.post("/",json={"a":1}).status_code==200
    assert c.post("/",content='{"a":1,"a":2}',headers={"content-type":"application/json"}).status_code==400
    assert c.post("/",json={"a":"x"*40}).status_code==413
