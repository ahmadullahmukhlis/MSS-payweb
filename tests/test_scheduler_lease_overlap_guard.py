import pytest
from pyweb.scheduler_lease_overlap_guard import ExclusiveCallback

def test_exclusive():
    class Leases:
        token="owner"
        released=[]
        def acquire(self,key,ttl):return self.token
        def release(self,key,owner):self.released.append((key,owner))
    leases=Leases()
    wrapped=ExclusiveCallback(leases,"daily",lambda:42)
    assert wrapped()==42
    assert leases.released==[("scheduler-overlap:daily","owner")]
    leases.token=None
    assert wrapped()=={"skipped":"overlap"}
    leases.token="owner"
    def fail():raise RuntimeError()
    with pytest.raises(RuntimeError):ExclusiveCallback(leases,"fail",fail)()
    assert leases.released[-1]==("scheduler-overlap:fail","owner")
