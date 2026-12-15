from pyweb.database import Database
from pyweb.distributed import DatabaseCache,CacheEntry

def test_database_cache_add_scopes_and_expiry(monkeypatch):
    now=[100]
    monkeypatch.setattr("pyweb.distributed.time.time",lambda:now[0])
    db=Database("sqlite:///:memory:")
    CacheEntry.__table__.create(db.engine)
    a=DatabaseCache(db,"a");b=DatabaseCache(db,"b")
    assert a.add("key",None,ttl=5)
    assert not a.add("key",1)
    assert b.add("key",2)
    now[0]=105
    assert a.add("key",3)
    assert a.get("key")==3 and b.get("key")==2
    db.engine.dispose()
