import pytest
from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import event
from pyweb import Database
from pyweb.live_components import LiveComponents,Instance
from pyweb.livewire_release import release_batch,release_inventory,release_plan_digest,release_confirmed_batch

class State(BaseModel):
    count:int=0

@pytest.fixture
def components(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"live.db"))
    Instance.__table__.create(db.engine)
    live=LiveComponents(db,lambda user,name,action:user!=3,lambda user:user)
    live.register("counter",State,"{{ count }}",lambda user:State(),lambda user,state:state.model_dump())
    yield live
    db.engine.dispose()

def entry(live,user=1):
    row=live._mount(user,"counter")
    return {"identity":row["instance"],"name":"counter","version":0}

def test_inventory_and_release_one_statement(components):
    rows=[entry(components) for _ in range(5)]
    statements=[]
    def observe(conn,cursor,statement,*args):
        statements.append(statement)
    event.listen(components.db.engine,"before_cursor_execute",observe)
    try:
        assert all(v["ready"] for v in release_inventory(components,1,rows))
        assert len([s for s in statements if s.lstrip().upper().startswith("SELECT")])==1
        statements.clear()
        assert release_confirmed_batch(components,1,rows,expected=release_plan_digest(rows))=={"released":5}
        assert len([s for s in statements if s.lstrip().upper().startswith("DELETE")])==1
        assert not any(v["ready"] for v in release_inventory(components,1,rows))
    finally:
        event.remove(components.db.engine,"before_cursor_execute",observe)

def test_stale_batch_rollback(components):
    a,b=entry(components),entry(components)
    with pytest.raises(HTTPException) as exc:
        release_batch(components,1,[a,{**b,"version":1}])
    assert exc.value.status_code==409
    assert all(v["ready"] for v in release_inventory(components,1,[a,b]))

def test_cross_owner_rollback(components):
    a,b=entry(components,1),entry(components,2)
    with pytest.raises(HTTPException):
        release_batch(components,1,[a,b])
    assert release_inventory(components,1,[a])[0]["ready"]
    assert release_inventory(components,2,[b])[0]["ready"]

def test_unauthorized_and_duplicate(components):
    a=entry(components)
    with pytest.raises(HTTPException) as exc:
        release_inventory(components,3,[a])
    assert exc.value.status_code==403
    with pytest.raises(ValueError):
        release_batch(components,1,[a,a])
