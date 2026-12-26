import asyncio
from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from pyweb.auth_guards import Principal,principal_async_policy_dependency

def test_async_principal_policy():
    manager=SimpleNamespace(require_principal=lambda *names:lambda request:Principal(1,{"role":"admin","private":"hidden"}))
    async def allow(principal,request):return principal.id==1 and request=="allowed"
    dep=principal_async_policy_dependency(manager,["role"],allow,"api")
    assert asyncio.run(dep("allowed"))=={"id":1,"role":"admin"}
    with pytest.raises(HTTPException) as exc:asyncio.run(dep("denied"))
    assert exc.value.status_code==403
