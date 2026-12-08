import pytest
from pyweb.services import Cache
from pyweb.distributed_cache_backend_contract import verify_backend
def test_backend():
    assert verify_backend(Cache())
    class Broken(Cache):
        def put(self,*args,**kwargs):pass
    with pytest.raises(RuntimeError):verify_backend(Broken())
