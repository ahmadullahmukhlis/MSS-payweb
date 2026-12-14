from fastapi import Header,HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel
from pyweb import Application,Database
from pyweb.live_components import LiveComponents,Instance
from pyweb.livewire_provider import LivewireProvider
class Counter(BaseModel):
    count:int=0
def test_provider_mounts_and_unmounts_components(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"components.db"));Instance.__table__.create(db.engine)
    components=LiveComponents(db,lambda u,n,a:u==1,lambda u:u)
    components.register("Counter",Counter,"{{ count }}",lambda u:Counter(),lambda u,s:s.model_dump())
    def current(x_user:int=Header(0)):
        if x_user!=1:raise HTTPException(401)
        return x_user
    app=Application(providers=[LivewireProvider(components,current)])
    assert app.container.resolve(LiveComponents) is components
    try:
        with TestClient(app) as client:
            assert client.post("/live-components/Counter/mount").status_code==401
            h={"X-User":"1"};r=client.post("/live-components/Counter/mount",headers=h).json()
            assert r["version"]==0
            assert client.post("/live-components/Counter/"+r["instance"]+"/unmount",json={"version":0},headers=h).status_code==204
    finally:db.engine.dispose()
