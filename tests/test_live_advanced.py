import json
import pytest
from fastapi import FastAPI, Header
from fastapi.testclient import TestClient
from pydantic import BaseModel
from pyweb.database import Database
from pyweb.live_components import LiveModel, Transition
from pyweb.live_advanced import AdvancedLive, Lifecycle, TemporaryFile

class State(BaseModel):
    count:int=0
    label:str=''
class Empty(BaseModel):pass
class FileInput(BaseModel):token:str

@pytest.fixture
def setup(tmp_path):
    db=Database('sqlite:///'+str(tmp_path/'advanced.db'));LiveModel.metadata.create_all(db.engine)
    live=AdvancedLive(db,lambda u,n,a:u!='denied',lambda u:u,upload_limit=300000)
    phases=[]
    def hook(phase):
        def invoke(user,state,patch,session):
            phases.append(phase);return state
        return invoke
    def consume(user,state,data,session):return Transition(State(count=len(live.consume_upload(session,user,data.token)),label=state.label))
    def rollback(user,state,data,session):
        live.consume_upload(session,user,data.token);raise RuntimeError('failed action')
    live.register_fragment('badge','<b>{{ value }}:{{ slot }}</b>',lambda u,p:p,lambda u,p:u!='blocked')
    live.register('counter',State,'<p>{{ count }}</p>{{ fragment("badge", {"value":label}, "<slot>") }}',lambda u:State(),lambda u,s:s.model_dump(),bindings=('label',),actions={'consume':(FileInput,consume),'rollback':(FileInput,rollback)},lifecycle=Lifecycle(**{p:hook(p) for p in ('hydrate','updating','updated','dehydrate')}),url_fields=('label',),stream=lambda u,s:iter([s.label,'second\nline']))
    app=FastAPI()
    def user(x_user:str=Header('one')):return x_user
    app.include_router(live.router(user))
    with TestClient(app,raise_server_exceptions=False) as c:yield c,live,phases
    db.engine.dispose()

def mount(c,**kw):return c.post('/live-components/counter/mount',**kw)
def path(r):return '/live-components/counter/'+r['instance']
def act(c,r,action='sync',patch=None,data=None,**kw):return c.post(path(r),json={'version':r['version'],'action':action,'patch':patch or {},'data':data or {}},**kw)
def upload(c,r,content,**kw):return c.post(path(r)+'/upload',content=content,headers={'content-type':'application/octet-stream',**kw})

def test_lifecycle_nested_slot_and_url(setup):
    c,live,phases=setup;r=mount(c).json();assert r['url']=={'label':''}
    out=act(c,r,patch={'label':'<script>unsafe</script>'}).json()
    assert out['url']=={'label':'<script>unsafe</script>'}
    assert '<b>&lt;script&gt;unsafe&lt;/script&gt;:&lt;slot&gt;</b>' in out['html']
    assert phases==['hydrate','updating','updated','dehydrate']
    assert mount(c,headers={'x-user':'blocked'}).status_code==403
    assert act(c,r).status_code==409


def test_upload_owner_instance_and_transaction(setup):
    c,live,_=setup;r=mount(c).json();other=mount(c).json()
    assert upload(c,r,b'x',**{'x-user':'two'}).status_code==404
    assert upload(c,r,b'x'*300001).status_code==413
    result=upload(c,r,b'x'*270000);assert result.status_code==200
    token=result.json()['upload'];data={'token':token}
    assert act(c,other,'consume',data=data).status_code==404
    assert act(c,r,'rollback',data=data).status_code==500
    out=act(c,r,'consume',data=data);assert out.status_code==200 and '<p>270000</p>' in out.json()['html']
    assert act(c,out.json(),'consume',data=data).status_code==404


def test_readonly_stream_and_expiry(setup):
    c,live,_=setup;r=mount(c).json();r=act(c,r,patch={'label':'hello'}).json()
    assert c.get(path(r)+'/stream',headers={'x-user':'two'}).status_code==404
    res=c.get(path(r)+'/stream');assert res.status_code==200 and res.headers['cache-control']=='no-store'
    assert [json.loads(s[6:]) for s in res.text.splitlines() if s.startswith('data: ')]==['hello','second\nline']
    token=upload(c,r,b'x').json()['upload']
    with live.db.transaction() as s:s.get(TemporaryFile,token).expires=0
    assert live.prune_uploads()==1
    assert act(c,r,'consume',data={'token':token}).status_code==404
    assert act(c,r).status_code==200
