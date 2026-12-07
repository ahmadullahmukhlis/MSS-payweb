import pytest
from fastapi import Request
from fastapi.testclient import TestClient
from pyweb import Application,Database,Model
from pyweb.auth import Auth
from pyweb.session_flash import SessionFlash,FlashEntry


@pytest.fixture
def setup(tmp_path):
    db=Database('sqlite:///'+str(tmp_path/'flash.sqlite'))
    auth=Auth(db,secure_cookies=False)
    Model.metadata.create_all(db.engine)
    flash=SessionFlash(auth.sessions)
    app=Application()
    app.include_router(auth.router)
    @app.post('/flash')
    def store(request:Request,data:dict):
        flash.put(request,'notice',data)
        return {'ok':True}
    @app.get('/flash')
    def read(request:Request):
        return {'value':flash.pull(request,'notice')}
    @app.get('/peek')
    def peek(request:Request):
        return {'value':flash.peek(request,'notice')}
    @app.delete('/flash')
    def forget(request:Request):
        return {'removed':flash.forget(request,'notice')}
    yield app,db
    db.engine.dispose()


def login(client,email):
    credentials={'email':email,'password':'example-password-123'}
    assert client.post('/auth/register',json=credentials).status_code==201
    response=client.post('/auth/session/login',json=credentials)
    assert response.status_code==200
    return {'X-CSRF-Token':response.json()['csrf_token']}


def test_flash_is_consumed_once_and_requires_csrf(setup):
    app,_=setup
    with TestClient(app) as client:
        assert client.get('/flash').status_code==401
        headers=login(client,'one@example.org')
        assert client.post('/flash',json={'ok':True}).status_code==403
        assert client.post('/flash',json={'notice':'saved'},headers=headers).status_code==200
        assert client.get('/peek').json()=={'value':{'notice':'saved'}}
        assert client.get('/flash').json()=={'value':{'notice':'saved'}}
        assert client.get('/flash').json()=={'value':None}


def test_session_isolation_logout_and_forget(setup):
    app,db=setup
    with TestClient(app) as one,TestClient(app) as two:
        h1=login(one,'one@example.org')
        h2=login(two,'two@example.org')
        assert one.post('/flash',json={'a':1},headers=h1).status_code==200
        assert two.get('/flash').json()=={'value':None}
        assert two.post('/flash',json={'b':2},headers=h2).status_code==200
        assert two.delete('/flash',headers=h2).json()=={'removed':True}
        assert one.get('/peek').json()=={'value':{'a':1}}
        assert one.post('/auth/session/logout',headers=h1).status_code==204
        with db.transaction() as s:assert FlashEntry.query(s).count()==0
