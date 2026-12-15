from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from contextlib import contextmanager
from pyweb.distributed import DatabaseCache,CacheEntry

def test_clear_only_selected_namespace():
    engine=create_engine("sqlite://")
    CacheEntry.__table__.create(engine)
    class DB:
        @contextmanager
        def transaction(self):
            with Session(engine) as session, session.begin():yield session
    a=DatabaseCache(DB(),"tenant%")
    b=DatabaseCache(DB(),"tenantX")
    a.put("x",1)
    b.put("x",2)
    assert a.clear()==1
    assert a.get("x") is None
    assert b.get("x")==2
    engine.dispose()
