
import pytest
from pyweb.database import Database
from pyweb.distributed import DatabaseCache,CacheEntry

def test_transactional_cache():
    db=Database("sqlite://")
    CacheEntry.__table__.create(db.engine)
    try:
        c=DatabaseCache(db,"a")
        other=c.namespace_view("b")
        assert c.put_many({"x":1,"y":None})==2
        other.put("x",100)
        assert c.get_or_fail("y") is None
        with pytest.raises(KeyError):
            c.get_or_fail("missing")
        expiry=c.expiration_snapshot(["x","missing"])
        assert expiry["x"]>0 and expiry["missing"] is None
        assert c.compare_and_swap("x",1,2)
        assert not c.compare_and_swap("x",True,3)
        assert c.expiration_snapshot(["x"])["x"]==expiry["x"]
        assert not c.compare_and_swap_many({"x":(2,5),"y":(1,3)})
        assert c.get("x")==2
        assert c.compare_and_swap_many({"x":(2,5),"y":(None,3)})
        assert c.replace_many({"x":6,"missing":9})=={"missing":False,"x":True}
        assert c.pull_many(["y","missing"])=={"y":3,"missing":None}
        assert c.compare_and_delete("x",6)
        c.put_many({"pref:1":1,"pref:2":2})
        assert c.clear_prefix("pref:")==2
        assert other.get("x")==100
    finally:
        db.dispose()
