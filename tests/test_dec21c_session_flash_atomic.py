import pytest
from types import SimpleNamespace
from starlette.datastructures import Headers
from fastapi.testclient import TestClient
from pyweb import Application,Database,Model
from pyweb.auth import Auth
from pyweb.session_flash import SessionFlash

@pytest.fixture
def flash(tmp_path):
    db=Database('sqlite:///'+str(tmp_path/'flash.sqlite'))
    auth=Auth(db,secure_cookies=False)
    Model.metadata.create_all(db.engine)
    app=Application()
    app.include_router(auth.router)
    with TestClient(app) as client:
        credentials={'email':'one@example.org','password':'example-password-123'}
        assert client.post('/auth/register',json=credentials).status_code==201
        response=client.post('/auth/session/login',json=credentials)
        assert response.status_code==200
        cookies={auth.sessions.cookie:client.cookies.get(auth.sessions.cookie)}
        read=SimpleNamespace(method='GET',cookies=cookies,headers=Headers({"Cookie": "; ".join(k+"="+v for k,v in cookies.items())}))
        write=SimpleNamespace(method='POST',cookies=cookies,headers=Headers({"Cookie": "; ".join(k+"="+v for k,v in cookies.items()),"X-CSRF-Token":response.json()["csrf_token"]}))
        service=SessionFlash(auth.sessions)
        service.put_many(write,{'a':None,'b':2})
        yield service,read,write
    db.engine.dispose()

def test_has(flash):
    s,r,w=flash
    assert s.has(r,'a') and not s.has(r,'c')
def test_peek_many(flash):
    s,r,w=flash
    assert s.peek_many(r,['a','c'])=={'a':None}
def test_existing_names(flash):
    s,r,w=flash
    assert s.existing_names(r,['b','c'])==('b',)
def test_missing_names(flash):
    s,r,w=flash
    assert s.missing_names(r,['a','c'])==('c',)
def test_count(flash):
    s,r,w=flash
    assert s.count(r)==2
def test_clear(flash):
    s,r,w=flash
    assert s.clear(w)==2 and s.count(r)==0
def test_forget_many(flash):
    s,r,w=flash
    assert s.forget_many(w,['a','c'])==1 and s.count(r)==1
def test_put_if_missing(flash):
    s,r,w=flash
    assert not s.put_if_missing(w,'a',5)
    assert s.put_if_missing(w,'c',5) and s.peek(r,'c')==5
def test_compare_and_swap(flash):
    s,r,w=flash
    assert not s.compare_and_swap(w,'b',True,4)
    assert s.compare_and_swap(w,'b',2,4) and s.peek(r,'b')==4
def test_pull_first(flash):
    s,r,w=flash
    assert s.pull_first(r,['c','a','b'])==('a',None)
    assert not s.has(r,'a') and s.has(r,'b')
