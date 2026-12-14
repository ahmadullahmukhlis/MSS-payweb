import pytest
from fastapi import HTTPException
from pydantic import BaseModel
from pyweb import Database
from pyweb.live_components import LiveComponents,Instance
from pyweb.livewire_release import release

class State(BaseModel):
    count:int=0

def test_release_enforces_owner_policy_and_version(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"live.db"))
    Instance.__table__.create(db.engine)
    live=LiveComponents(db,lambda user,name,action:user!=3,lambda user:user)
    live.register("counter",State,"{{ count }}",lambda user:State(),lambda user,state:state.model_dump())
    result=live._mount(1,"counter")
    identity=result["instance"]
    for user,version,status in [(2,0,404),(1,1,409),(3,0,403)]:
        with pytest.raises(HTTPException) as exc:release(live,user,"counter",identity,version)
        assert exc.value.status_code==status
    assert release(live,1,"counter",identity,0)
    with pytest.raises(HTTPException) as exc: release(live,1,"counter",identity,0)
    assert exc.value.status_code==404
    db.engine.dispose()
