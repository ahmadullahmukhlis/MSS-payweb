import html,re,secrets,hashlib
from urllib.parse import urlsplit,parse_qs
import pytest
from fastapi.testclient import TestClient
from pyweb import Application,Database,Model,Settings
from pyweb.auth import Auth
from pyweb.oauth import OAuthServer,PublicClient,ConfidentialClient,pkce
from pyweb.security import Encryption
from pyweb.release import checks
from pyweb.passkey_routes import passkey_router
from pyweb.accounts import AccountState
from pyweb.passkeys import Passkey

@pytest.fixture
def setup(tmp_path,request):
    db=Database('sqlite:///'+str(tmp_path/'release.sqlite'));Model.metadata.create_all(db.engine)
    # Keep all ordinary release tests on the default bearer configuration.
    # Only explicit SPA integration tests opt into cookie authentication.
    auth=Auth(db,secure_cookies=False,encryption=Encryption([Encryption.key()]),
              spa_sessions=getattr(request,"param",False))
    app=Application();app.include_router(auth.router)
    service=OAuthServer(auth,{'demo':PublicClient('Demo','https://client.example/callback'),'other':PublicClient('Other','https://other.example/callback'),'server':ConfidentialClient('Server','https://server.example/callback',hashlib.sha256(('s'*43).encode()).hexdigest()),'refresh':ConfidentialClient('Refresh','https://refresh.example/callback',hashlib.sha256(('r'*43).encode()).hexdigest(),refresh_enabled=True)},b'x'*32)
    app.include_router(service.router)
    auth.limiter.limit=100
    client=TestClient(app);data={'email':'user@example.org','password':'a-test-password-123'}
    token=client.post('/auth/register',json=data).json()['access_token'];csrf=client.post('/auth/session/login',json=data).json()['csrf_token']
    return db,auth,app,client,data,token,csrf

def request_params(verifier):return dict(client_id='demo',redirect_uri='https://client.example/callback',response_type='code',scope='profile:read',state='client-state',code_challenge_method='S256',code_challenge=pkce(verifier))
def consent(client,params):
    r=client.get('/oauth/authorize',params=params);assert r.status_code==200
    assert 'frame-ancestors' in r.headers['content-security-policy']
    return html.unescape(re.search('name="consent" value="([^"]+)"',r.text)[1])
def approve(client,params):
    token=consent(client,params);r=client.post('/oauth/authorize',data={'consent':token,'decision':'allow'},follow_redirects=False);assert r.status_code==303
    q=parse_qs(urlsplit(r.headers['location']).query);assert q['state']==['client-state']
    return q['code'][0],token

def exchange(client,params,code,verifier):return client.post('/oauth/token',data=dict(grant_type='authorization_code',client_id=params['client_id'],redirect_uri=params['redirect_uri'],code=code,code_verifier=verifier))

def test_oauth_flow_and_revocation(setup):
    db,auth,app,client,_,_,_=setup;v=secrets.token_urlsafe(48);p=request_params(v);code,token=approve(client,p)
    assert client.post('/oauth/authorize',data={'consent':token,'decision':'allow'},follow_redirects=False).status_code==400
    assert exchange(client,p,code,'x'*43).status_code==400
    r=exchange(client,p,code,v);assert r.status_code==200;assert r.headers['cache-control']=='no-store'
    access=r.json()['access_token'];h={'Authorization':'Bearer '+access}
    assert client.get('/oauth/profile',headers=h).json()=={'user_id':1,'scope':'profile:read'}
    assert client.get('/auth/me',headers=h).status_code==401
    assert exchange(client,p,code,v).status_code==400
    assert client.post('/oauth/revoke',data={'client_id':'other','token':access}).status_code==200
    assert client.get('/oauth/profile',headers=h).status_code==200
    assert client.post('/oauth/revoke',data={'client_id':'demo','token':access}).status_code==200
    assert client.get('/oauth/profile',headers=h).status_code==401

def test_oauth_redirect_and_session_binding(setup):
    _,_,app,client,_,_,csrf=setup;v=secrets.token_urlsafe(48);p=request_params(v)
    assert client.get('/oauth/authorize',params={**p,'redirect_uri':'https://client.example.evil/callback'}).status_code==400
    assert client.get('/oauth/authorize',params={**p,'code_challenge_method':'plain'}).status_code==400
    assert client.get('/oauth/authorize',params={**p,'scope':'admin'}).status_code==400
    token=consent(client,p);other=TestClient(app)
    assert other.post('/oauth/authorize',data={'consent':token,'decision':'allow'},follow_redirects=False).status_code==401
    code,_=approve(client,p);r=exchange(client,p,code,v);access=r.json()['access_token'];h={'Authorization':'Bearer '+access}
    assert client.post('/auth/session/logout',headers={'X-CSRF-Token':csrf}).status_code==204
    assert client.get('/oauth/profile',headers=h).status_code==401

def test_release_check(tmp_path):
    (tmp_path/'.env').write_text('test');(tmp_path/'.env').chmod(0o644)
    issues=checks(Settings(environment='production',debug=True,cors_origins=('*',)),{},tmp_path)
    assert {'debug','key','cors','env_permissions'} <= {i['code'] for i in issues if i['level']=='error'}
    (tmp_path/'.env').chmod(0o600)
    assert checks(Settings(environment='production',database_url='postgresql://localhost/db'),{'APP_KEY':Encryption.key()},tmp_path)==[]

@pytest.mark.parametrize("setup",[True],indirect=True,ids=["spa-enabled"])
def test_passkey_router_orchestration(setup):
    db,auth,app,client,data,token,_=setup
    from pyweb.passkeys import Passkeys
    register_token="r"*43
    login_token="l"*43
    class Stub:
        _account_version=staticmethod(Passkeys._account_version)
        def registration_options(self,uid,email,*,version):
            with db.transaction() as s:assert version==self._account_version(s,uid)
            return register_token,'{"challenge":"mock"}'
        def register(self,uid,ceremony,credential,*,bound):
            assert ceremony==register_token and bound is True
            with db.transaction() as s:s.add(Passkey(id="demo-key",user_id=uid,public_key=b"mock",sign_count=0))
            return "demo-key"
        def authentication_options(self,uid,*,version):
            with db.transaction() as s:assert version==self._account_version(s,uid)
            return login_token,'{"challenge":"mock"}'
        def authenticate(self,uid,ceremony,credential,*,bound,on_verified):
            assert ceremony==login_token and bound is True
            with db.transaction() as s:return on_verified(s,uid)
    app.include_router(passkey_router(auth,Stub()));h={'Authorization':'Bearer '+token}
    assert client.post('/auth/passkeys/enroll/start',headers=h,json={'password':'wrong-password-123'}).status_code==401
    assert client.post('/auth/passkeys/enroll/start',headers=h,json={'password':data['password']}).json()['ceremony']==register_token
    assert client.post('/auth/passkeys/enroll/finish',headers=h,json={'ceremony':register_token,'credential':{}}).json()['id']=='demo-key'
    assert client.get('/auth/passkeys',headers=h).json()==[{'id':'demo-key'}]
    assert auth.spa_sessions is True
    assert client.get('/auth/passkeys/capabilities').json()["browser_login"] is True
    start=client.post('/auth/passkeys/login/start',json={'email':data['email']})
    assert start.status_code==200,start.text
    assert start.json()["ceremony"]==login_token
    result=client.post('/auth/passkeys/login/finish',json={'email':data['email'],'ceremony':login_token,'credential':{}})
    assert result.status_code==200,result.text
    assert len(result.json()["csrf_token"])==43
    assert "httponly" in result.headers["set-cookie"].lower()
    session=client.get("/auth/session/me")
    assert session.status_code==200,session.text
    assert session.json()["email"]==data["email"]
    with db.transaction() as s:
        state=s.get(AccountState,1)
        if state is None:s.add(AccountState(user_id=1,verified=1,mfa_secret='enabled',last_step=0))
        else:state.mfa_secret="enabled"
    assert client.post('/auth/passkeys/login/start',json={'email':data['email']}).status_code==400


def test_shared_rate_limit(tmp_path,monkeypatch):
    from pyweb.distributed import SharedRateLimiter
    db=Database('sqlite:///'+str(tmp_path/'limit.sqlite'));Model.metadata.create_all(db.engine)
    now=120;monkeypatch.setattr('pyweb.distributed.time.time',lambda:now)
    a,b=SharedRateLimiter(db,3,60),SharedRateLimiter(db,3,60)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=6) as pool:
        hits=list(pool.map(lambda i:(a if i%2 else b).allow('shared'),range(12)))
    assert sum(hits)==3;assert b.allow('different')
    now=180;assert a.allow('shared');assert b.prune()==2

@pytest.mark.parametrize('kind',['react','vue','svelte','vanilla'])
def test_vite_auth_starters(tmp_path,monkeypatch,kind):
    from pyweb.scaffold import new_project
    monkeypatch.chdir(tmp_path);root=new_project('demo',kind)/'frontend'/'src'
    assert 'Dashboard' in (root/'account.js').read_text()
    assert 'Switch to registration' in (root/'account.js').read_text()
    api=(root/'api.js').read_text(); assert '/auth/me' in api and '/auth/logout' in api and 'authenticate' in api

def test_oauth_denied_consent_cannot_be_replayed(setup):
    _,_,_,client,_,_,_=setup
    verifier=secrets.token_urlsafe(48)
    params=request_params(verifier)
    marker=consent(client,params)
    response=client.post('/oauth/authorize',data={'consent':marker,'decision':'deny'},follow_redirects=False)
    assert response.status_code==303
    query=parse_qs(urlsplit(response.headers['location']).query)
    assert query=={'error':['access_denied'],'state':['client-state']}
    for decision in ('allow','deny'):
        replay=client.post('/oauth/authorize',data={'consent':marker,'decision':decision},follow_redirects=False)
        assert replay.status_code==400
        assert replay.json()['error']=='invalid_request'


def test_oauth_form_limits(setup):
    _,_,_,client,_,_,_=setup
    headers={'Content-Type':'application/x-www-form-urlencoded'}
    for raw in ('grant_type='+'a'*16384,'grant_type=authorization_code&grant_type=authorization_code'):
        response=client.post('/oauth/token',content=raw,headers=headers)
        assert response.status_code==400
        assert response.json()['error']=='invalid_request'

def test_confidential_client_requires_basic_and_pkce(setup):
    _,_,_,client,_,_,_=setup
    verifier=secrets.token_urlsafe(48)
    params={**request_params(verifier),'client_id':'server','redirect_uri':'https://server.example/callback'}
    code,_=approve(client,params)
    data={'grant_type':'authorization_code','code':code,'redirect_uri':params['redirect_uri'],'code_verifier':verifier}
    assert client.post('/oauth/token',data={**data,'client_id':'server'}).status_code==401
    assert client.post('/oauth/token',data=data,auth=('server','x'*43)).status_code==401
    assert client.post('/oauth/token',data={**data,'client_id':'demo'},auth=('server','s'*43)).status_code==401
    assert client.post('/oauth/token',data={**data,'client_secret':'s'*43,'client_id':'server'}).status_code==401
    assert client.post('/oauth/token',data={**data,'code_verifier':'x'*43},auth=('server','s'*43)).status_code==400
    response=client.post('/oauth/token',data=data,auth=('server','s'*43))
    assert response.status_code==200
    access=response.json()['access_token']
    headers={'Authorization':'Bearer '+access}
    assert client.get('/oauth/profile',headers=headers).status_code==200
    assert client.post('/oauth/revoke',data={'client_id':'server','token':access}).status_code==401
    assert client.post('/oauth/revoke',data={'token':access},auth=('server','s'*43)).status_code==200
    assert client.get('/oauth/profile',headers=headers).status_code==401
    assert client.post('/oauth/token',data=data,auth=('server','s'*43)).status_code==400


def test_confidential_configuration_and_secret_repr():
    secret='s'*43
    digest=hashlib.sha256(secret.encode()).hexdigest()
    client=ConfidentialClient('Server','https://example.org/callback',digest)
    assert digest not in repr(client)
    with pytest.raises(ValueError):
        ConfidentialClient('Server','http://localhost/callback',digest)
    with pytest.raises(ValueError):
        ConfidentialClient('Server','https://example.org/callback',secret)

def refresh_pair(client):
    verifier=secrets.token_urlsafe(48)
    params={**request_params(verifier),'client_id':'refresh','redirect_uri':'https://refresh.example/callback'}
    code,_=approve(client,params)
    response=client.post('/oauth/token',data={'grant_type':'authorization_code','code':code,
        'redirect_uri':params['redirect_uri'],'code_verifier':verifier},auth=('refresh','r'*43))
    assert response.status_code==200
    return response.json()


def rotate(client,raw,auth=('refresh','r'*43),**extra):
    return client.post('/oauth/token',data={'grant_type':'refresh_token','refresh_token':raw,**extra},auth=auth)


def profile_with(client,access):
    return client.get('/oauth/profile',headers={'Authorization':'Bearer '+access})


def test_refresh_rotation_and_family_replay(setup):
    db,_,_,client,_,_,_=setup
    first=refresh_pair(client)
    assert rotate(client,first['refresh_token'],auth=('server','s'*43)).status_code==400
    assert rotate(client,first['refresh_token'],scope='admin').status_code==400
    response=rotate(client,first['refresh_token'])
    assert response.status_code==200 and response.headers['cache-control']=='no-store'
    second=response.json()
    assert second['refresh_token']!=first['refresh_token']
    assert profile_with(client,first['access_token']).status_code==401
    assert profile_with(client,second['access_token']).status_code==200
    from pyweb.oauth import OAuthGrant
    from sqlalchemy import select
    with db.transaction() as s:
        rows=list(s.scalars(select(OAuthGrant)))
        assert not any(row.digest in (first['refresh_token'],second['refresh_token']) for row in rows)
        assert any(row.kind=='used_refresh' for row in rows)
    assert rotate(client,first['refresh_token']).status_code==400
    assert profile_with(client,second['access_token']).status_code==401
    assert rotate(client,second['refresh_token']).status_code==400


def test_refresh_revocation_and_session_logout(setup):
    _,_,_,client,_,_,csrf=setup
    first=refresh_pair(client)
    assert client.post('/oauth/revoke',data={'token':first['refresh_token']},auth=('refresh','r'*43)).status_code==200
    assert profile_with(client,first['access_token']).status_code==401
    assert rotate(client,first['refresh_token']).status_code==400
    second=refresh_pair(client)
    assert client.post('/auth/session/logout',headers={'X-CSRF-Token':csrf}).status_code==204
    assert rotate(client,second['refresh_token']).status_code==400
    assert profile_with(client,second['access_token']).status_code==401


def test_refresh_opt_in_and_absolute_expiry(setup):
    db,_,_,client,_,_,_=setup
    v=secrets.token_urlsafe(48);p=request_params(v);code,_=approve(client,p)
    public=exchange(client,p,code,v)
    assert public.status_code==200 and 'refresh_token' not in public.json()
    pair=refresh_pair(client)
    from pyweb.oauth import OAuthGrant
    from sqlalchemy import select
    with db.transaction() as s:
        family=s.scalars(select(OAuthGrant).where(OAuthGrant.kind=='family')).one()
        expiry=family.expires
    rotated=rotate(client,pair['refresh_token']).json()
    assert 'refresh_token' in rotated
    with db.transaction() as s:
        active=s.scalars(select(OAuthGrant).where(OAuthGrant.kind=='refresh')).one()
        assert active.expires==expiry
        family=s.scalars(select(OAuthGrant).where(OAuthGrant.kind=='family')).one()
        family.expires=0
    assert rotate(client,rotated['refresh_token']).status_code==400
