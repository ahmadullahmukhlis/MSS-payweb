import time
import pytest
from types import SimpleNamespace
from starlette.datastructures import Headers
from fastapi import HTTPException
from pyweb import Database
from pyweb.auth import User
from pyweb.security import Sessions,BrowserSession,digest
from pyweb.session_flash import FlashEntry
from pyweb.session_flash_transactions import ConditionalFlash,FlashStateChange,FlashChange

def test_quota_covers_all_mutations(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"flash.db"))
    try:
        for model in (User,BrowserSession,FlashEntry):model.__table__.create(db.engine)
        raw="a"*43;csrf="b"*43
        with db.transaction() as s:
            s.add(User(id=1,email="one@example.test",password_hash="unused"));s.flush()
            s.add(BrowserSession(digest=digest(raw),user_id=1,csrf=digest(csrf),expires=int(time.time())+120))
        request=SimpleNamespace(method="POST",headers=Headers({"Cookie":"session="+raw,"X-CSRF-Token":csrf}))
        flash=ConditionalFlash(Sessions(db,cookie="session"),max_entries=2,max_bytes=12)
        flash.put_many(request,{"a":"1234","b":"5678"})
        assert flash.quota_status(request)=={"entries":2,"bytes":12,"max_entries":2,"max_bytes":12,"truncated":False,"over_quota":False}
        operations=[lambda:flash.put(request,"c",None),
                    lambda:flash.put_if_missing(request,"c",None),
                    lambda:flash.put_all_if_missing(request,{"c":0}),
                    lambda:flash.copy_if_missing(request,"a","c"),
                    lambda:flash.compare_and_swap(request,"a","1234","12345"),
                    lambda:flash.compare_batch(request,[FlashChange("a","1234","12345")]),
                    lambda:flash.compare_states(request,[FlashStateChange("c",False,value=0)])]
        for operation in operations:
            with pytest.raises(HTTPException) as error:operation()
            assert error.value.status_code==409
            assert flash.peek_many(request,["a","b","c"])=={"a":"1234","b":"5678"}
        assert flash.rename_if_missing(request,"a","c")
        assert flash.compare_states(request,[FlashStateChange("c",True,"1234",remove=True),FlashStateChange("a",False,value="😀")])
        assert flash.quota_status(request)["bytes"]==12
        assert flash.forget(request,"a")
        assert flash.put_if_missing(request,"a",None)
        assert flash.clear(request)==2
    finally:db.dispose()
