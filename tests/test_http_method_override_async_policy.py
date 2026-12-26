from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.http_method_override import override_async_middleware

def test_override():
    app=FastAPI()
    @app.delete("/items")
    def delete():return {"deleted":True}
    async def authorize(scope,method):return method=="DELETE" and (b"x-allow",b"yes") in scope["headers"]
    client=TestClient(override_async_middleware(app,authorize,enabled=True))
    assert client.post("/items",headers={"x-http-method-override":"DELETE"}).status_code==403
    assert client.post("/items",headers={"x-http-method-override":"DELETE","x-allow":"yes"}).json()=={"deleted":True}
    assert client.post("/items",headers={"x-http-method-override":"GET"}).status_code==400
