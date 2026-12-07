from concurrent.futures import ThreadPoolExecutor
import pytest
from fastapi import FastAPI, Header
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict
from pyweb.database import Database
from pyweb.live_components import LiveComponents, LiveModel, Instance, Transition, Upload

class State(BaseModel):
    count:int=0
    label:str=''
class Empty(BaseModel):pass
class FileInput(BaseModel):file:Upload

@pytest.fixture
def setup(tmp_path):
    db=Database('sqlite:///'+str(tmp_path/'live.db'));LiveModel.metadata.create_all(db.engine)
    live=LiveComponents(db,lambda u,n,a:u!='denied' and a!='blocked',lambda u:u,max_body=400000)
    calls=[]
    def increment(u,state,data,session):
        calls.append(u);return Transition(State(count=state.count+1,label=state.label),('updated',))
    def upload(u,state,data,session):return Transition(State(count=len(data.file.bytes()),label=state.label))
    def failure(u,state,data,session):raise RuntimeError('private failure')
    live.register('counter',State,'<p>{{ count }} {{ label }} {{ double }}</p>',lambda u:State(),lambda u,s:{**s.model_dump(),'double':s.count*2},bindings=('label',),actions={'increment':(Empty,increment),'upload':(FileInput,upload),'failure':(Empty,failure),'blocked':(Empty,increment)},events=('updated',))
    app=FastAPI()
    def user(x_user:str=Header('one')):return x_user
    app.include_router(live.router(user))
    with TestClient(app,raise_server_exceptions=False) as c:yield c,live,calls
    db.engine.dispose()

def mount(c):return c.post('/live-components/counter/mount').json()
def act(c,r,action='sync',patch=None,data=None,**kwargs):
    return c.post('/live-components/counter/'+r['instance'],json={'version':r['version'],'action':action,'patch':patch or {},'data':data or {}},**kwargs)

def test_lifecycle_bindings_computed_events_and_replay(setup):
    c,live,calls=setup;r=mount(c)
    response=act(c,r,'increment',{'label':'<script>private</script>'});assert response.status_code==200
    result=response.json();assert result['version']==1 and result['events']==['updated'] and '&lt;script&gt;' in result['html'] and result['html'].endswith(' 2</p>')
    assert response.headers['cache-control']=='no-store' and calls==['one']
    assert act(c,r,'increment').status_code==409 and calls==['one']
    assert act(c,result,'refresh').status_code==200

def test_policy_owner_and_validation(setup):
    c,live,calls=setup;r=mount(c)
    assert act(c,r,'increment',headers={'X-User':'two'}).status_code==404
    assert act(c,r,'blocked').status_code==403
    assert act(c,r,patch={'count':99}).status_code==422
    err=act(c,r,patch={'label':{'private':'secret'}});assert err.status_code==422 and 'secret' not in err.text
    assert act(c,r,'increment',data={'extra':'private'}).status_code==422
    assert calls==[] and act(c,r,'increment').status_code==200
    assert c.post('/live-components/counter/mount',headers={'X-User':'denied'}).status_code==403

def test_failed_action_rolls_back_version(setup):
    c,live,calls=setup;r=mount(c)
    assert act(c,r,'failure').status_code==500
    assert act(c,r,'increment').status_code==200

def test_concurrent_versions(setup):
    c,live,calls=setup;r=mount(c)
    with ThreadPoolExecutor(max_workers=2) as pool:statuses=list(pool.map(lambda _:act(c,r,'increment').status_code,range(2)))
    assert sorted(statuses)==[200,409] and calls==['one']

def test_upload_body_limits_and_prune(setup):
    c,live,calls=setup;r=mount(c)
    assert act(c,r,'upload',data={'file':{'content':'!!'}}).status_code==422
    assert act(c,r,'upload',data={'file':{'content':'YQ=='}}).json()['html'].startswith('<p>1 ')
    url='/live-components/counter/'+r['instance']
    assert c.post(url,content='x'*400001,headers={'Content-Type':'application/json'}).status_code==413
    assert c.post(url,content='{"action":"a","action":"b"}',headers={'Content-Type':'application/json'}).status_code==422
    with live.db.transaction() as s:s.get(Instance,r['instance']).expires=0
    assert live.prune()==1 and act(c,r).status_code==404
