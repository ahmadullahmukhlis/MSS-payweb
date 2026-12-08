import pytest
from pyweb.distributed_lease_context_manager import lease_scope,LeaseUnavailable
def test_scope():
    class Leases:
        def __init__(self):self.token=None
        def acquire(self,key,ttl):
            if self.token:return None
            self.token="owner"
            return self.token
        def release(self,key,token):
            assert token==self.token
            self.token=None
    leases=Leases()
    with pytest.raises(ValueError):
        with lease_scope(leases,"job"):
            with pytest.raises(LeaseUnavailable):
                with lease_scope(leases,"job"):pass
            raise ValueError("task failed")
    assert leases.token is None
