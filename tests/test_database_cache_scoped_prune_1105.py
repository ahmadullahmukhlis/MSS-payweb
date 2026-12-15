from pyweb.database import Database
from pyweb.distributed import DatabaseCache,CacheEntry

def test_namespace_prune_preserves_other_rows(monkeypatch):
    clock=[100]
    monkeypatch.setattr("pyweb.distributed.time.time",lambda:clock[0])
    db=Database("sqlite:///:memory:")
    CacheEntry.__table__.create(db.engine)
    a=DatabaseCache(db,"a_");b=DatabaseCache(db,"ab")
    a.put("old",1,ttl=1);a.put("keep",2);b.put("old",3,ttl=1)
    clock[0]=101
    assert a.prune_namespace(limit=1)=={"removed":1,"more":False}
    with db.transaction() as s:
        assert s.get(CacheEntry,"ab:old") is not None
    assert a.get("keep")==2
    db.engine.dispose()
