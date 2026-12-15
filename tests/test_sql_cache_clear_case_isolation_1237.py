from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from contextlib import contextmanager
from pyweb.distributed import DatabaseCache,CacheEntry

def test_clear_preserves_different_case_namespace():
    engine=create_engine("sqlite://")
    CacheEntry.__table__.create(engine)
    class DB:
        @contextmanager
        def transaction(self):
            with Session(engine) as session,session.begin():yield session
    a=DatabaseCache(DB(),"Tenant")
    b=DatabaseCache(DB(),"tenant")
    a.put("x",1)
    b.put("x",2)
    assert a.clear()==1
    assert not a.has("x")
    assert b.get("x")==2
    engine.dispose()
