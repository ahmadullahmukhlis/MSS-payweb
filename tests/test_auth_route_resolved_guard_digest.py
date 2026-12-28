import pytest
from pyweb.auth_route_guard_registry import guard_route_resolved_digest,guard_route_resolved_confirm

from pyweb.auth_guards import AuthManager,CallbackGuard
from pyweb.auth_route_guard_registry import GuardProfiles

def Profiles(guards):
    manager=AuthManager()
    for name in ("token","session"):
        manager.register(name,CallbackGuard(lambda request:None))
    return GuardProfiles(manager,{"api":guards})

def test_resolved_digest():
    policies={"POST /items":{"profile":"api","mode":"required"}}
    a,b=Profiles(("token","session")),Profiles(("session","token"))
    digest=guard_route_resolved_digest(a,policies)
    assert guard_route_resolved_confirm(a,policies,digest)["POST /items"]["guards"]==("token","session")
    with pytest.raises(ValueError):guard_route_resolved_confirm(b,policies,digest)
