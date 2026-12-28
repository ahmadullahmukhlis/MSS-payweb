import json,time,hashlib,base64
from urllib.parse import urlsplit,parse_qs
import httpx,jwt,pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from pyweb import Application,Database,Model,Encryption
from pyweb.auth import Auth
from pyweb.accounts import Accounts,AccountState
from pyweb.recovery import RecoveryCode
from pyweb.social import SocialConfig,SocialLogin,SocialIdentity
from sqlalchemy import select
DATA={'email':'local@example.org','password':'strong-password-123'}
@pytest.fixture
def setup(tmp_path):
    db=Database('sqlite:///'+str(tmp_path/'auth.db'));Model.metadata.create_all(db.engine)
    auth=Auth(db,secure_cookies=False,encryption=Encryption([Encryption.key()]));app=Application();app.include_router(auth.router)
    return db,auth,app

def test_recovery(setup,monkeypatch):
    db,auth,app=setup;now=[1800000000];monkeypatch.setattr(time,'time',lambda:now[0])
    with TestClient(app) as c:
        token=c.post('/auth/register',json=DATA).json()['access_token'];h={'Authorization':'Bearer '+token}
        assert c.post('/auth/mfa/enroll/start',json={'password':'wrong-password-123'},headers=h).status_code==401
        r=c.post('/auth/mfa/enroll/start',json={'password':DATA['password']},headers=h);assert r.status_code==200,r.text
        e=r.json();otp=Accounts.code(e['secret'],now[0]//30)
        r=c.post('/auth/mfa/enroll/confirm',json={'password':DATA['password'],'otp':otp,'enrollment_token':e['enrollment_token']},headers=h);assert r.status_code==200,r.text
        codes=r.json()['recovery_codes'];assert len(set(codes))==10
        assert c.get('/auth/me',headers=h).status_code==401
        with db.transaction() as s:assert all(row.digest not in codes for row in s.scalars(select(RecoveryCode)))
        assert c.post('/auth/login',json=DATA).status_code==401
        r=c.post('/auth/login',json={**DATA,'recovery_code':codes[0]});assert r.status_code==200,r.text
        h={'Authorization':'Bearer '+r.json()['access_token']}
        assert c.get('/auth/mfa/recovery/status',headers=h).json()=={'remaining':9}
        assert c.post('/auth/login',json={**DATA,'recovery_code':codes[0]}).status_code==401
        now[0]+=60;otp=Accounts.code(e['secret'],now[0]//30)
        r=c.post('/auth/mfa/recovery/rotate',json={'password':DATA['password'],'otp':otp},headers=h);assert r.status_code==200,r.text
        assert set(r.json()['recovery_codes']).isdisjoint(codes)
        assert c.get('/auth/me',headers=h).status_code==401
        assert c.post('/auth/login',json={**DATA,'recovery_code':codes[1]}).status_code==401

def google_mock():
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    jwk=json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()));jwk.update(kid='test',alg='RS256',use='sig')
    ctx={'email':'social@example.org','subject':'google-123','nonce':'','challenge':'','verified':True}
    def transport(r):
        if r.url.host=='oauth2.googleapis.com':
            form=parse_qs(r.content.decode());assert form['code']==['abc']
            assert base64.urlsafe_b64encode(hashlib.sha256(form['code_verifier'][0].encode()).digest()).rstrip(b'=').decode()==ctx['challenge']
            claims={'iss':'https://accounts.google.com','sub':ctx['subject'],'aud':ctx.get('aud','client'),'iat':int(time.time()),'exp':int(time.time())+60,'nonce':ctx['nonce'],'email':ctx['email'],'email_verified':ctx['verified']}
            return httpx.Response(200,json={'id_token':jwt.encode(claims,key,algorithm='RS256',headers={'kid':'test'})})
        assert r.url.host=='www.googleapis.com';return httpx.Response(200,json={'keys':[jwk]})
    return ctx,httpx.Client(transport=httpx.MockTransport(transport))

def start(c,ctx,provider='google'):
    r=c.get('/auth/social/'+provider+'/start',follow_redirects=False);assert r.status_code==302,r.text
    q=parse_qs(urlsplit(r.headers['location']).query);assert q['code_challenge_method']==['S256']
    ctx.update(challenge=q['code_challenge'][0],nonce=q.get('nonce',[''])[0]);return q['state'][0]

def callback(c,state,provider='google'):
    return c.get('/auth/social/'+provider+'/callback',params={'state':state,'code':'abc'})

def install_google(auth,app,http):
    app.include_router(SocialLogin(auth,{'google':SocialConfig('client','secret','http://localhost/auth/social/google/callback')},http=http).router)

def test_google_state_signature_login_and_replay(setup):
    db,auth,app=setup;ctx,http=google_mock();install_google(auth,app,http)
    with TestClient(app) as c:
        state=start(c,ctx)
        with TestClient(app) as attacker:assert callback(attacker,state).status_code==400
        assert callback(c,'wrong').status_code==400
        r=callback(c,state);assert r.status_code==200,r.text
        uid=r.json()['user']['id'];assert c.get('/auth/session/me').json()['email']==ctx['email']
        assert callback(c,state).status_code==400
        with db.transaction() as s:assert s.get(AccountState,uid).verified==1
        assert callback(c,start(c,ctx)).json()['user']['id']==uid

def test_google_bad_claims_and_collision(setup):
    db,auth,app=setup;ctx,http=google_mock();install_google(auth,app,http)
    with TestClient(app) as c:
        c.post('/auth/register',json=DATA)
        for changes,expected in [({'email':DATA['email']},409),({'email':'other@example.org','verified':False},401),({'verified':True,'aud':'attacker'},401)]:
            ctx.update(changes);r=callback(c,start(c,ctx));assert r.status_code==expected,r.text
        ctx['aud']='client';state=start(c,ctx);ctx['nonce']='wrong';assert callback(c,state).status_code==401

def test_github_verified_email(setup):
    db,auth,app=setup
    def transport(r):
        if r.url.host=='github.com':return httpx.Response(200,json={'access_token':'provider-token'})
        assert r.headers['Authorization']=='Bearer provider-token'
        if r.url.path=='/user':return httpx.Response(200,json={'id':12345,'email':'untrusted@example.org'})
        return httpx.Response(200,json=[{'email':'valid@example.org','primary':True,'verified':True}])
    http=httpx.Client(transport=httpx.MockTransport(transport));app.include_router(SocialLogin(auth,{'github':SocialConfig('client','secret','http://localhost/auth/social/github/callback')},http=http).router)
    with TestClient(app) as c:
        r=callback(c,start(c,{},'github'),'github');assert r.status_code==200,r.text
        assert r.json()['user']['email']=='valid@example.org'
        with db.transaction() as s:assert s.get(SocialIdentity,('github','12345')) is not None

def test_disabled_and_insecure(setup):
    db,auth,app=setup;app.include_router(SocialLogin(auth,{}).router)
    with TestClient(app) as c:assert c.get('/auth/social/google/start').status_code==404
    with pytest.raises(ValueError):SocialConfig('id','secret','http://example.org/callback')


def test_google_mfa_cannot_be_bypassed(setup):
    db,auth,app=setup;ctx,http=google_mock();install_google(auth,app,http)
    with TestClient(app) as c:
        uid=callback(c,start(c,ctx)).json()['user']['id']
        secret=Accounts.new_secret();auth.accounts.enable_mfa(uid,secret,Accounts.code(secret,int(time.time())//30))
        assert callback(c,start(c,ctx)).status_code==403
        assert c.get('/auth/session/me').status_code==401

def test_generated_cli_and_migration(tmp_path,monkeypatch):
    from pyweb.scaffold import new_project
    from pyweb.cli import main
    from pyweb.migrations import Migrator
    from sqlalchemy import inspect
    monkeypatch.chdir(tmp_path);p=new_project('demo','angular')
    db=Database('sqlite:///'+str(p/'database/app.sqlite3'));m=Migrator(db,p/'database/migrations');m.upgrade()
    assert {'mfa_recovery_codes','social_attempts','social_identities'}<=set(inspect(db.engine).get_table_names())
    applied=m.history()
    target="0003_social_recovery.py"
    assert target in applied
    for _ in range(len(applied)-applied.index(target)):
        assert m.rollback()
    assert m.history()==applied[:applied.index(target)]
    assert 'social_attempts' not in inspect(db.engine).get_table_names()
    assert 'users' in inspect(db.engine).get_table_names()
    m.upgrade()
    assert m.history()==applied
    assert 'social_attempts' in inspect(db.engine).get_table_names()
    db.dispose()
    assert 'GOOGLE_OAUTH_CALLBACK=' in (p/'.env.example').read_text()
    import os,subprocess,sys
    from pathlib import Path
    env={**os.environ,'PYTHONPATH':str(Path(__file__).resolve().parents[1]/'src')}
    def cli(*args): return subprocess.check_output([sys.executable,'-m','pyweb.cli',*args],text=True,cwd=p.resolve(),env=env)
    assert 'auth:prune' in cli('list')
    assert 'google disabled' in cli('auth:providers')
    assert 'social_attempts 0' in cli('auth:prune')
