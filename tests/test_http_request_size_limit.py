from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.http_request_size_limit import RequestSizeLimit

def test_limit():
    app=FastAPI()
    app.add_middleware(RequestSizeLimit,max_bytes=3)
    @app.post("/")
    async def endpoint(request:Request): return {"size":len(await request.body())}
    client=TestClient(app)
    assert client.post("/",content=b"abc").json()=={"size":3}
    assert client.post("/",content=b"abcd").status_code==413
