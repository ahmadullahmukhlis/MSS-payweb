from contextlib import contextmanager

class LeaseUnavailable(RuntimeError):pass

@contextmanager
def lease_scope(leases,key,*,ttl=30):
    if not isinstance(key,str) or not key or type(ttl) is not int or ttl<1:raise ValueError("Invalid lease")
    token=leases.acquire(key,ttl)
    if token is None:raise LeaseUnavailable("Lease unavailable")
    try:yield token
    finally:leases.release(key,token)
