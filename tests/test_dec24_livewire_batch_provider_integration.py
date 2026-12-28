import pytest
from fastapi import Header,HTTPException,Depends
from fastapi.testclient import TestClient
from pydantic import BaseModel
from pyweb import Application,Database
from pyweb.live_components import LiveComponents,Instance
from pyweb.livewire_provider import LivewireProvider

class State(BaseModel):
    count:int=0

def current(x_user:int=Header(0)):
    if x_user<=0:raise HTTPException(401)
    return x_user

def gate(x_operator:str=Header("")):
    if x_operator!="yes":raise HTTPException(403)

@pytest.fixture
def setup(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"live.db"))
    Instance.__table__.create(db.engine)
    live=LiveComponents(db,lambda u,n,a:u!=3,lambda u:u)
    live.register("Counter",State,"{{ count }}",lambda u:State(),lambda u,s:s.model_dump())
    yield live
    db.engine.dispose()

def entry(live,user=1):
    return {"name":"Counter","identity":live._mount(user,"Counter")["instance"],"version":0}

def test_preview_and_confirmation(setup):
    rows=[entry(setup),entry(setup)]
    app=Application(providers=[LivewireProvider(setup,current,batch_release=True)])
    with TestClient(app) as c:
        path="/live-components/unmount-batch"
        headers={"X-User":"1"}
        response=c.post(path+"/preview",headers=headers,json={"entries":rows})
        assert response.status_code==200 and response.json()["ready"]
        assert response.headers["cache-control"]=="no-store"
        result=response.json()
        assert c.post(path,headers=headers,json={"entries":rows,"digest":"0"*64}).status_code==422
        assert c.post(path,headers=headers,json={"entries":rows,"digest":result["digest"]}).json()=={"released":2}
        assert not c.post(path+"/preview",headers=headers,json={"entries":rows}).json()["ready"]

def test_owner_policy_and_dependencies(setup):
    rows=[entry(setup)]
    app=Application(providers=[LivewireProvider(setup,current,batch_release=True,dependencies=[Depends(gate)])])
    with TestClient(app) as c:
        path="/live-components/unmount-batch/preview"
        assert c.post(path,json={"entries":rows}).status_code in (401,403)
        assert c.post(path,headers={"X-User":"1"},json={"entries":rows}).status_code==403
        assert not c.post(path,headers={"X-User":"2","X-Operator":"yes"},json={"entries":rows}).json()["ready"]
        assert c.post(path,headers={"X-User":"3","X-Operator":"yes"},json={"entries":rows}).status_code==403

def test_opt_in_and_invalid_option(setup):
    with pytest.raises(ValueError):LivewireProvider(setup,current,batch_release=1)
    app=Application(providers=[LivewireProvider(setup,current)])
    with TestClient(app) as c:
        assert c.post("/live-components/unmount-batch",headers={"X-User":"1"},json={}).status_code==404


def test_static_batch_routes_and_dynamic_component_routes_coexist(setup):
    app=Application(providers=[LivewireProvider(setup,current,batch_release=True)])
    with TestClient(app) as c:
        headers={'X-User':'1'}
        mount=c.post('/live-components/Counter/mount',headers=headers)
        assert mount.status_code==200
        row={'name':'Counter','identity':mount.json()['instance'],'version':0}
        preview=c.post('/live-components/unmount-batch/preview',headers=headers,json={'entries':[row]})
        assert preview.status_code==200 and preview.json()['ready'] is True
