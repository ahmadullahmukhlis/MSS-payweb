from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.distributed import DatabaseCache,CacheEntry

def test_prune_namespace_preserves_other_case(monkeypatch):
    engine=create_engine("sqlite://")
    CacheEntry.__table__.create(engine)
    class DB:
        @contextmanager
        def transaction(self):
            with Session(engine) as session,session.begin():yield session
    db=DB()
    a=DatabaseCache(db,"Tenant")
    b=DatabaseCache(db,"tenant")
    clock=[100]
    monkeypatch.setattr("pyweb.distributed.time.time",lambda:clock[0])
    a.put("x",1,ttl=1)
    b.put("x",2,ttl=1)
    clock[0]=102
    assert a.prune_namespace()=={"removed":1,"more":False}
    with db.transaction() as session:
        assert session.get(CacheEntry,"tenant:x") is not None
        assert session.get(CacheEntry,"Tenant:x") is None
    engine.dispose()
