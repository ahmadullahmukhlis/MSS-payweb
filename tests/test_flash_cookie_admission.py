from fastapi import Request,HTTPException
from fastapi.testclient import TestClient
from pyweb.session_flash import SessionFlash
from pyweb.security import Sessions
from test_session_flash import setup,login

def test_flash_rejects_ambiguous_credentials(setup):
    app,db=setup
    with TestClient(app) as c:
        headers=login(c,'flash@example.org')
        assert c.post('/flash',json={'ok':True},headers=headers).status_code==200
        raw=c.cookies.get('pyweb_session')
        assert c.get('/peek',headers={'Cookie':f'pyweb_session={raw}; pyweb_session={raw}'}).status_code==401
        assert c.get('/flash',headers={'Authorization':'Bearer '+'a'*43}).status_code==401
        assert c.post('/flash',json={'ok':False},headers=[('X-CSRF-Token',headers['X-CSRF-Token']),('X-CSRF-Token',headers['X-CSRF-Token'])]).status_code==403
        assert c.get('/peek').json()=={'value':{'ok':True}}

def test_post_consumption_requires_csrf(setup):
    app,db=setup
    flash=SessionFlash(Sessions(db,secure=False))
    @app.post('/consume')
    def consume(request:Request):return flash.pull_many(request,['notice'])
    with TestClient(app) as c:
        h=login(c,'post@example.org')
        assert c.post('/flash',json={'saved':True},headers=h).status_code==200
        assert c.post('/consume').status_code==403
        assert c.post('/consume',headers=h).json()=={'notice':{'saved':True}}
        assert c.post('/consume',headers=h).json()=={}
