import hashlib,hmac,json,time
from types import SimpleNamespace
import pytest,httpx
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sqlalchemy import inspect
from pyweb import Application,Database,Model
from pyweb.auth import Auth,User
from pyweb.queue import Queue
from pyweb.advanced import Metrics
from pyweb.distributed import DatabaseCache,Leases,DistributedScheduler,BroadcastBus
from pyweb.agents import PersistentVectorIndex,Agent
from pyweb.billing import StripeWebhooks,StripeCheckout,Subscription
from pyweb.operations import operator_router
from pyweb.reactive import Components
from pyweb.passkeys import Passkeys
from pyweb.inertia_starter import install,mount_inertia
from pyweb.scaffold import new_project
from pyweb.migrations import Migrator

@pytest.fixture
def db(tmp_path):
    db=Database('sqlite:///'+str(tmp_path/'platform.sqlite'));Model.metadata.create_all(db.engine);return db

def test_shared_cache_and_leases(db,monkeypatch):
    a,b=DatabaseCache(db),DatabaseCache(db);a.put('x',{'a':1},2);assert b.get('x')=={'a':1};b.put('x',2);assert a.get('x')==2
    now=int(time.time());monkeypatch.setattr('pyweb.distributed.time.time',lambda:now)
    l=Leases(db);token=l.acquire('x',2);assert token and l.acquire('x',2) is None;assert not l.release('x','wrong')
    monkeypatch.setattr('pyweb.distributed.time.time',lambda:now+3);next_token=l.acquire('x',2);assert next_token and next_token!=token;assert not l.release('x',token);assert l.release('x',next_token)
    a.forget('x');assert b.get('x') is None

def test_scheduler_and_bus(db):
    a,b=DistributedScheduler(db),DistributedScheduler(db);seen=[]
    for scheduler in (a,b):scheduler.every('daily',60,lambda:seen.append(1))
    now=int(time.time());a.tick(now);b.tick(now);assert seen==[1];a.tick(now+60);b.tick(now+60);assert seen==[1,1]
    bus=BroadcastBus(db);first=bus.publish('orders',{'id':1});bus.publish('private',{'id':2});last=bus.publish('orders',{'id':3});assert BroadcastBus(db).poll('orders',first)==[{'id':last,'payload':{'id':3}}]

def test_vector_and_agent(db):
    v=PersistentVectorIndex(db,'test',2);v.put('a',[1,0],'first');v.put('b',[0,1],'second');PersistentVectorIndex(db,'other',2).put('a',[1,0],'private')
    assert PersistentVectorIndex(db,'test',2).search([1,0],1)[0]['text']=='first';assert v.remove('a');assert v.search([1,0])[0]['id']=='b'
    class P:
        def __init__(self,answers):self.answers=iter(answers)
        def complete(self,messages):return next(self.answers)
    assert Agent(P(['{"tool":"lookup","arguments":{"id":1}}','{"answer":"done"}']),{'lookup':lambda id:id}).run('search')=='done'
    with pytest.raises(ValueError):Agent(P(['{"tool":"shell","arguments":{}}'])).run('bad')
    with pytest.raises(RuntimeError):Agent(P(['{"tool":"lookup","arguments":{"id":1}}']),{'lookup':lambda id:id},1).run('loop')

def test_billing(db):
    now=int(time.time());service=StripeWebhooks(db,'testsecret')
    def signed(id,created,status):
        body=json.dumps({'id':id,'type':'customer.subscription.updated','created':created,'data':{'object':{'id':'sub_test','customer':'cus_test','status':status}}}).encode();sig=hmac.new(b'testsecret',str(now).encode()+b'.'+body,hashlib.sha256).hexdigest();return body,f't={now},v1={sig}'
    body,sig=signed('evt1',now,'active');assert service.handle(body,sig,now);assert not service.handle(body,sig,now)
    assert service.handle(*signed('evt2',now-1,'canceled'),now)
    with db.transaction() as s:assert s.get(Subscription,'sub_test').status=='active'
    with pytest.raises(ValueError):service.handle(body,sig,now+301)
    with pytest.raises(ValueError):service.handle(body+b' ',sig,now)
    def handler(req):
        assert req.headers['Idempotency-Key']=='request-1';assert b'price_test' in req.content;return httpx.Response(200,json={'id':'cs_test','url':'https://checkout.stripe.com/test'})
    checkout=StripeCheckout('sk_test',{'monthly':'price_test'},'https://example.org/success','https://example.org/cancel',httpx.Client(transport=httpx.MockTransport(handler)))
    assert checkout.create('monthly','cus_test','request-1')['id']=='cs_test'
    with pytest.raises(ValueError):checkout.create('unapproved','cus_test','x')

def test_operator_and_components(db):
    auth=Auth(db);queue=Queue(db,max_attempts=1);queue.register('broken',lambda x:1/0);job=queue.dispatch('broken',{'secret':'never show'});queue.once();metrics=Metrics();app=Application();app.include_router(auth.router);app.include_router(operator_router(auth,queue,metrics,[1]))
    class Input(BaseModel): value:int
    state={}
    components=Components(lambda user,name:user['id']==1);components.register('counter','<p>{{ value }}</p>',lambda user:{'value':state.get(user['id'],0)}, {'set':(Input,lambda user,data:state.update({user['id']:data.value}))});app.include_router(components.router(auth.current_user))
    with TestClient(app) as c:
        def register(email):return {'Authorization':'Bearer '+c.post('/auth/register',json={'email':email,'password':'test-long-password-123'}).json()['access_token']}
        a=register('admin@example.org');b=register('user@example.org');assert c.get('/operations/queues').status_code==401;assert c.get('/operations/queues',headers=b).status_code==403
        response=c.get('/operations/queues',headers=a);assert response.status_code==200 and 'never show' not in response.text;assert c.post(f'/operations/queues/{job}/retry',headers=a).status_code==200
        assert c.post('/components/counter',headers=b,json={'action':'set','data':{'value':3}}).status_code==403
        assert c.post('/components/counter',headers=a,json={'action':'missing','data':{}}).status_code==400
        assert c.post('/components/counter',headers=a,json={'action':'set','data':{'value':'bad'}}).status_code==422
        assert c.post('/components/counter',headers=a,json={'action':'set','data':{'value':3}}).json()['html']=='<p>3</p>'

def test_passkey_ceremony_storage(db):
    with db.transaction() as s:uid=User.create(s,email='pass@example.org',password_hash='unused').id
    p=Passkeys(db,'localhost','http://localhost:8000',backend=SimpleNamespace())
    raw,challenge=p._start(uid,'register');assert len(challenge)==32
    with pytest.raises(ValueError):p._consume(uid,'login',raw)
    assert p._consume(uid,'register',raw)==challenge
    with pytest.raises(ValueError):p._consume(uid,'register',raw)

def test_inertia_starter_and_protocol(tmp_path):
    target=install(tmp_path);assert '@inertiajs/react' in (target/'package.json').read_text();assert 'createInertiaApp' in (target/'src/app.jsx').read_text()
    build=tmp_path/'public/inertia';build.mkdir(parents=True);(build/'app.js').write_text('// stub asset, protocol test only')
    app=Application();assert mount_inertia(app,build)
    with TestClient(app) as c:
        r=c.get('/inertia');assert r.status_code==200 and 'data-page' in r.text and '/inertia-assets/app.js' in r.text
        r=c.get('/inertia/about',headers={'X-Inertia':'true'});assert r.json()['component']=='About' and r.headers['X-Inertia']=='true'
        assert c.get('/inertia/about',headers={'X-Inertia':'true','X-Inertia-Version':'old'}).status_code==409
        assert c.get('/inertia',headers={'X-Inertia':'true','X-Inertia-Partial-Component':'Welcome','X-Inertia-Partial-Data':'unknown'}).json()['props']=={'pageHead':{'title':'Welcome to PyWeb','description':'PyWeb Inertia demonstration'}}

def test_new_migration(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    p=new_project('demo')
    db=Database('sqlite:///'+str(p/'database/app.sqlite3'))
    try:
        m=Migrator(db,p/'database/migrations')
        m.upgrade()
        original=m.history()
        assert 'pyweb_vectors' in inspect(db.engine).get_table_names()
        oauth='0005_oauth_grants.py'
        platform='0004_platform_services.py'
        assert original.index(platform)==original.index(oauth)-1
        for _ in range(len(original)-original.index(oauth)):
            assert m.rollback()
        assert m.history()==original[:original.index(oauth)]
        assert 'pyweb_oauth_grants' not in inspect(db.engine).get_table_names()
        assert 'pyweb_vectors' in inspect(db.engine).get_table_names()
        assert m.rollback()
        assert 'pyweb_vectors' not in inspect(db.engine).get_table_names()
        m.upgrade()
        assert m.history()==original
        assert {'pyweb_cache','pyweb_vectors','pyweb_oauth_grants'}<=set(inspect(db.engine).get_table_names())
    finally:
        db.dispose()


def test_billing_webhook_route(db):
    from pyweb.billing import webhook_router
    app=Application();app.include_router(webhook_router(StripeWebhooks(db,'secret')))
    now=int(time.time());body=json.dumps({'id':'evt_route','type':'invoice.paid','created':now}).encode();sig=hmac.new(b'secret',str(now).encode()+b'.'+body,hashlib.sha256).hexdigest()
    with TestClient(app) as c:
        assert c.post('/billing/stripe/webhook',content=body).status_code==400
        headers={'Stripe-Signature':f't={now},v1={sig}'}
        assert c.post('/billing/stripe/webhook',content=body,headers=headers).json()['processed'] is True
        assert c.post('/billing/stripe/webhook',content=body,headers=headers).json()['processed'] is False

def test_broadcast_authorization_and_component_client(db,tmp_path):
    from pyweb.distributed import broadcast_router
    from pyweb.reactive_client import install
    bus=BroadcastBus(db);bus.publish('orders',{'id':1});auth=Auth(db);app=Application();app.include_router(auth.router);app.include_router(broadcast_router(bus,auth.current_user,lambda user,channel:user['id']==1 and channel=='orders'))
    with TestClient(app) as c:
        token=c.post('/auth/register',json={'email':'operator@example.org','password':'test-long-password-123'}).json()['access_token'];headers={'Authorization':'Bearer '+token}
        assert c.get('/broadcast/orders').status_code==401
        assert c.get('/broadcast/private',headers=headers).status_code==403
        assert c.get('/broadcast/orders',headers=headers).json()[0]['payload']=={'id':1}
    assert 'mountComponent' in install(tmp_path).read_text()
    with pytest.raises(FileExistsError):install(tmp_path)
