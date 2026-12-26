from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.http_body_deadline import intake_policy,intake_restrict,install_body_deadline

def test_ceiling_applies_to_overrides_and_default():
    app=FastAPI()
    @app.post("/items")
    async def items(request:Request):return {"size":len(await request.body())}
    install_body_deadline(app,routes={("POST","/items"):intake_policy(max_bytes=100)},ceiling=intake_policy(max_bytes=3))
    client=TestClient(app)
    assert client.post("/items",content=b"abc").json()=={"size":3}
    assert client.post("/items",content=b"abcd").status_code==413
    assert intake_restrict(intake_policy(max_bytes=10,max_messages=8,seconds=4),intake_policy(max_bytes=20,max_messages=3,seconds=2))=={"max_bytes":10,"max_messages":3,"seconds":2}
