from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.security_request_content_encoding_policy import IdentityEncodingOnly
def test_encoding():
    app=FastAPI()
    app.add_middleware(IdentityEncodingOnly)
    @app.post("/")
    def save():return {"ok":True}
    c=TestClient(app)
    assert c.post("/",json={}).status_code==200
    assert c.post("/",headers={"Content-Encoding":"gzip"},content=b"x").status_code==415
    assert c.post("/",headers={"Content-Encoding":"identity"},content=b"x").status_code==200
