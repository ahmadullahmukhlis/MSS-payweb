from pyweb.database import Database
from pyweb.distributed import DatabaseCache,CacheEntry

def test_pull_is_scoped_and_expiry_aware(monkeypatch):
    clock=[100]
    monkeypatch.setattr("pyweb.distributed.time.time",lambda:clock[0])
    db=Database("sqlite:///:memory:")
    CacheEntry.__table__.create(db.engine)
    a=DatabaseCache(db,"a");b=DatabaseCache(db,"b")
    a.put("key",None);b.put("key",2)
    assert a.pull("key","missing") is None
    assert a.pull("key","missing")=="missing"
    assert b.get("key")==2
    a.put("expired",3,ttl=1)
    clock[0]=101
    assert a.pull("expired","missing")=="missing"
    db.engine.dispose()
