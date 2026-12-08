from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.http_request_content_type_policy import require_media_types

def test_media():
    app=FastAPI()
    @app.post("/")
    def create(media=Depends(require_media_types("application/json"))):return {"type":media}
    client=TestClient(app)
    assert client.post("/",json={}).status_code==200
    assert client.post("/",data={"a":1}).status_code==415
