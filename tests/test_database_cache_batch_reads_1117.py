from pyweb.database import Database
from pyweb.distributed import DatabaseCache,CacheEntry

def test_database_batch_reads(monkeypatch):
    clock=[100]
    monkeypatch.setattr("pyweb.distributed.time.time",lambda:clock[0])
    db=Database("sqlite:///:memory:")
    CacheEntry.__table__.create(db.engine)
    a=DatabaseCache(db,"a");b=DatabaseCache(db,"b")
    a.put("null",None);a.put("old",1,ttl=1);b.put("other",3)
    clock[0]=101
    assert a.get_many(["null","old","other"],"missing")=={"null":None,"old":"missing","other":"missing"}
    db.engine.dispose()
