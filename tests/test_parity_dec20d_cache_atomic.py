from contextlib import contextmanager
import pytest
from pyweb.cache_atomic import run_locked

def test_lock_callback_contract():
    events=[]
    class Cache:
        @contextmanager
        def hold(self,name,ttl):
            events.append("acquired")
            try:yield name
            finally:events.append("released")
    async def invalid(lock):return lock
    with pytest.raises(TypeError):run_locked(Cache(),"orders",invalid)
    assert events==["acquired","released"]
    assert run_locked(Cache(),"orders",lambda lock:lock)=="orders"
