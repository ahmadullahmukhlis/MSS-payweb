import pytest
from types import SimpleNamespace
from starlette.datastructures import Headers
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pyweb import Application,Database,Model
from pyweb.auth import Auth
from pyweb.session_flash_transactions import TransactionalFlash,FlashChange
@pytest.fixture
def flash(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"flash.sqlite"))
    auth=Auth(db,secure_cookies=False)
    Model.metadata.create_all(db.engine)
    app=Application();app.include_router(auth.router)
    with TestClient(app) as client:
        credentials={"email":"one@example.org","password":"example-password-123"}
        assert client.post("/auth/register",json=credentials).status_code==201
        response=client.post("/auth/session/login",json=credentials)
        assert response.status_code==200
        cookies={auth.sessions.cookie:client.cookies.get(auth.sessions.cookie)}
        r=SimpleNamespace(method="GET",cookies=cookies,headers=Headers({"Cookie": "; ".join(k+"="+v for k,v in cookies.items())}))
        w=SimpleNamespace(method="POST",cookies=cookies,headers=Headers({"Cookie": "; ".join(k+"="+v for k,v in cookies.items()),"X-CSRF-Token":response.json()["csrf_token"]}))
        service=TransactionalFlash(auth.sessions);service.put_many(w,{"a":None,"b":2})
        yield service,r,w
    db.engine.dispose()
def test_plan(flash):
    s,r,w=flash
    assert s.transition_plan([FlashChange("a",None,3)])[0][0]=="a"
    with pytest.raises(ValueError):s.transition_plan([FlashChange("a",None)]*2)
def test_compare_batch(flash):
    s,r,w=flash
    assert not s.compare_batch(w,[FlashChange("a",None,3),FlashChange("b",True,4)])
    assert s.peek_many(r,["a","b"])=={"a":None,"b":2}
    assert s.compare_batch(w,[FlashChange("a",None,3),FlashChange("b",2,4)])
    assert s.peek_many(r,["a","b"])=={"a":3,"b":4}
def test_require(flash):
    s,r,w=flash
    with pytest.raises(HTTPException) as e:s.require_batch(w,[FlashChange("b",9,5)])
    assert e.value.status_code==409
def test_delete(flash):
    s,r,w=flash
    assert s.delete_if_equal(w,"a",None) and not s.has(r,"a")
def test_replace(flash):
    s,r,w=flash
    assert s.replace_if_equal(w,{"a":None,"b":2},{"a":1,"b":3})
def test_put_all(flash):
    s,r,w=flash
    assert not s.put_all_if_missing(w,{"a":5,"c":6})
    assert not s.has(r,"c")
    assert s.put_all_if_missing(w,{"c":5,"d":6})
def test_pull_all(flash):
    s,r,w=flash
    assert s.pull_all_present(r,["a","missing"]) is None
    assert s.has(r,"a")
    assert s.pull_all_present(r,["a","b"])=={"a":None,"b":2}
    assert s.count(r)==0
def test_pull_when(flash):
    s,r,w=flash
    assert s.pull_when(r,["a","b"],lambda _:False) is None
    assert s.count(r)==2
    assert s.pull_when(r,["a","b"],lambda v:v["b"]==2)=={"a":None,"b":2}
def test_rename(flash):
    s,r,w=flash
    assert not s.rename_if_missing(w,"a","b")
    assert s.rename_if_missing(w,"b","c")
    assert not s.has(r,"b") and s.peek(r,"c")==2
def test_copy(flash):
    s,r,w=flash
    assert s.copy_if_missing(w,"b","c")
    assert s.peek_many(r,["b","c"])=={"b":2,"c":2}
def test_csrf(flash):
    s,r,w=flash
    bad=SimpleNamespace(method="POST",cookies=w.cookies,headers=Headers({"Cookie": "; ".join(k+"="+v for k,v in w.cookies.items())}))
    with pytest.raises(HTTPException) as e:s.delete_if_equal(bad,"a",None)
    assert e.value.status_code==403
