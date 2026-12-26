import time
from types import SimpleNamespace
from starlette.datastructures import Headers
import pytest
from fastapi import HTTPException
from pyweb import Database
from pyweb.auth import User
from pyweb.security import BrowserSession,digest,Sessions
from pyweb.session_flash import FlashEntry
from pyweb.session_flash_transactions import ConditionalFlash,FlashStateChange as Change

@pytest.fixture
def flash():
    db=Database("sqlite://")
    for model in (User,BrowserSession,FlashEntry):model.__table__.create(db.engine)
    with db.transaction() as s:
        s.add(User(id=1,email="user@example.org",password_hash="x"));s.flush()
        s.add(BrowserSession(digest=digest("a"*43),user_id=1,csrf=digest("b"*43),expires=int(time.time())+120))
    service=ConditionalFlash(Sessions(db,cookie="session"))
    read=SimpleNamespace(method="GET",cookies={"session":"a"*43},headers=Headers({"Cookie":"session="+"a"*43}))
    write=SimpleNamespace(method="POST",cookies=read.cookies,headers=Headers({"Cookie":"session="+"a"*43,"X-CSRF-Token":"b"*43}))
    service.put_many(write,{"a":None,"b":2})
    yield service,read,write
    db.engine.dispose()

def test_mixed_changes(flash):
    s,r,w=flash
    assert s.compare_states(w,[Change("a",True,None,3),Change("b",True,2,remove=True),Change("c",False,value=None)])
    assert s.peek_many(r,["a","b","c"])=={"a":3,"c":None}

def test_absent_distinct_from_null(flash):
    s,r,w=flash
    assert not s.compare_states(w,[Change("a",False,value=1)])
    assert s.has(r,"a") and s.peek(r,"a") is None

def test_conflict_rolls_back(flash):
    s,r,w=flash
    assert not s.compare_states(w,[Change("c",False,value=4),Change("b",True,True,5)])
    assert not s.has(r,"c") and s.peek(r,"b")==2

def test_missing_existing_conflict(flash):
    s,r,w=flash
    assert not s.compare_states(w,[Change("c",True,None,1)])

def test_preview_private(flash):
    s,r,w=flash
    result=s.preview_states(r,[Change("a",True,None,5),Change("c",False,value=2)])
    assert result=={"ready":True,"changes":({"name":"a","present":True,"matches":True},{"name":"c","present":False,"matches":True})}
    assert s.peek(r,"a") is None and not s.has(r,"c")

def test_require_conflict(flash):
    s,r,w=flash
    with pytest.raises(HTTPException) as error:s.require_states(w,[Change("a",False,value=2)])
    assert error.value.status_code==409 and error.value.headers["Cache-Control"]=="no-store"

def test_duplicate_and_invalid_transition(flash):
    s,r,w=flash
    for changes in ([Change("c",False,remove=True)],[Change("c",False,value=1)]*2,[Change("a",1,value=1)]):
        with pytest.raises(ValueError):s.compare_states(w,changes)

def test_plan_budget(flash):
    s,r,w=flash
    with pytest.raises(ValueError):s.state_plan([Change(str(i)+"x",False,value="a"*8000) for i in range(5)])
    with pytest.raises(ValueError):s.state_plan([Change("k"+str(i),False,value="a"*8000) for i in range(5)])

def test_snapshot_budget_preserves_values(flash):
    s,r,w=flash
    for i in range(5):s.put(w,"k"+str(i),"x"*8000)
    with pytest.raises(ValueError):s.compare_states(w,[Change("k"+str(i),False,value=1) for i in range(5)])
    assert s.peek(r,"k0")=="x"*8000

def test_csrf_required(flash):
    s,r,w=flash
    bad=SimpleNamespace(method="POST",cookies=w.cookies,headers=Headers({"Cookie":"session="+"a"*43}))
    with pytest.raises(HTTPException) as error:s.compare_states(bad,[Change("c",False,value=1)])
    assert error.value.status_code==403 and not s.has(r,"c")
