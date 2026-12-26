import pytest
from pyweb.auth_route_guard_registry import guard_route_resolved_digest,guard_route_resolved_confirm

class Profiles:
    def __init__(self,guards):self.values=guards
    def has(self,name):return name=="api"
    def guards(self,name):return self.values

def test_resolved_digest():
    policies={"POST /items":{"profile":"api","mode":"required"}}
    a,b=Profiles(("token","session")),Profiles(("session","token"))
    digest=guard_route_resolved_digest(a,policies)
    assert guard_route_resolved_confirm(a,policies,digest)["POST /items"]["guards"]==("token","session")
    with pytest.raises(ValueError):guard_route_resolved_confirm(b,policies,digest)
