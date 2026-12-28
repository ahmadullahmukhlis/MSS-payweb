from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.fortify import fortify_router

def test_account_limit_is_checked_before_lookup():
    class Limiter:
        def __init__(self): self.keys=[]
        def allow(self,key):
            self.keys.append(key)
            return not key.startswith("account:reset:")
    limit=Limiter()
    auth=SimpleNamespace(db=None,current_user=lambda:{"id":1})
    app=FastAPI()
    app.include_router(fortify_router(auth,lambda *a:None,limiter=limit))
    client=TestClient(app)
    one=client.post("/account/password/forgot",json={"email":"Person@example.org"})
    two=client.post("/account/password/forgot",json={"email":"person@example.org"})
    assert one.status_code==two.status_code==202
    assert one.json()==two.json()
    keys=[k for k in limit.keys if k.startswith("account:reset:")]
    assert len(keys)==2 and keys[0]==keys[1]
    assert "person" not in keys[0]
    assert one.headers["Cache-Control"]=="private, no-store"
