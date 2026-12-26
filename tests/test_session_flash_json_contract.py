import time
from types import SimpleNamespace
from starlette.datastructures import Headers
import pytest
from pyweb import Database
from pyweb.auth import User
from pyweb.security import BrowserSession,digest,Sessions
from pyweb.session_flash import FlashEntry
from pyweb.session_flash_transactions import TransactionalFlash,FlashChange

def setup():
    db=Database("sqlite://")
    for model in (User,BrowserSession,FlashEntry):model.__table__.create(db.engine)
    with db.transaction() as s:
        s.add(User(id=1,email="user@example.org",password_hash="x"));s.flush()
        s.add(BrowserSession(digest=digest("a"*43),user_id=1,csrf=digest("b"*43),expires=int(time.time())+120))
    service=TransactionalFlash(Sessions(db,cookie="session"))
    read=SimpleNamespace(method="GET",cookies={"session":"a"*43},headers=Headers({"Cookie":"session="+"a"*43}))
    write=SimpleNamespace(method="POST",cookies=read.cookies,headers=Headers({"Cookie":"session="+"a"*43,"X-CSRF-Token":"b"*43}))
    return db,service,read,write

@pytest.mark.parametrize("value",[{1:"x"},{"x":(1,2)},float("nan"),"\ud800"])
def test_all_write_paths_reject_lossy_values(value):
    db,flash,r,w=setup()
    for call in (lambda:flash.put(w,"a",value),lambda:flash.put_many(w,{"a":value}),
                 lambda:flash.put_if_missing(w,"a",value),
                 lambda:flash.put_all_if_missing(w,{"a":value}),
                 lambda:flash.transition_plan([FlashChange("a",None,value)])):
        with pytest.raises(ValueError):call()
    assert flash.count(r)==0

def test_corrupt_value_is_not_consumed():
    db,flash,r,w=setup()
    flash.put(w,"a",1)
    with db.transaction() as s:
        s.get(FlashEntry,flash._key(digest("a"*43),"a")).value='{"x":1,"x":2}'
    with pytest.raises(ValueError):flash.pull(r,"a")
    assert flash.has(r,"a")

def test_async_predicate_rejected_without_consuming():
    db,flash,r,w=setup()
    flash.put(w,"a",{"list":[1,None]})
    async def condition(value):return True
    with pytest.raises(TypeError):flash.pull_if(r,"a",condition)
    assert flash.pull(r,"a")=={"list":[1,None]}
