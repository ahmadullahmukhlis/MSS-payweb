import pytest
from sqlalchemy import create_engine,event
from sqlalchemy.orm import Session
from pyweb.cache_transactional_invalidation import scoped_invalidation,invalidate_keys

class Cache:
    def __init__(self):
        self.keys=[]
    def forget(self,key):
        self.keys.append(key)

def test_commit_dedup_and_detach():
    cache=Cache()
    with Session(create_engine("sqlite://")) as session:
        session.begin()
        with scoped_invalidation(session,cache,["a","a","b"],actor="u",authorize=lambda *a:True) as state:
            assert not cache.keys
            session.commit()
        assert state["status"]=="completed"
        assert cache.keys==["a","b"]
        session.begin()
        session.commit()
        assert cache.keys==["a","b"]

def test_rollback_never_invalidates():
    cache=Cache()
    with Session(create_engine("sqlite://")) as session:
        session.begin()
        with scoped_invalidation(session,cache,["a"],actor="u",authorize=lambda *a:True) as state:
            session.rollback()
        assert state["status"]=="rolled_back"
        assert not cache.keys

def test_early_exit_detaches():
    cache=Cache()
    with Session(create_engine("sqlite://")) as session:
        session.begin()
        with scoped_invalidation(session,cache,["a"],actor="u",authorize=lambda *a:True) as state:
            pass
        assert state["status"]=="detached"
        session.commit()
        assert not cache.keys

def test_async_backend_not_reported_success():
    class AsyncCache:
        async def forget(self,key):
            return True
    assert invalidate_keys(AsyncCache(),["a"])=={"completed":(),"failures":{"a":"TypeError"}}

def test_failure_after_commit_reported():
    class Bad:
        def forget(self,key):
            raise OSError("cache unavailable")
    with Session(create_engine("sqlite://")) as session:
        session.begin()
        with pytest.raises(RuntimeError,match="invalidation incomplete"):
            with scoped_invalidation(session,Bad(),["a"],actor="u",authorize=lambda *a:True,require_success=True):
                session.commit()
        assert not session.in_transaction()

def test_authorization_denied_before_registration():
    with Session(create_engine("sqlite://")) as session:
        session.begin()
        with pytest.raises(PermissionError):
            scoped_invalidation(session,Cache(),["a","b"],actor="u",authorize=lambda a,k:k=="a")
