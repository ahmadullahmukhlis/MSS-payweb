import asyncio
import pytest
from fastapi import HTTPException
from pyweb.auth_guards import AuthManager,CallbackGuard,Principal,principal_async_policy_dependency


def test_async_policy_disposes_deferred_results_and_denies_access():
    async def run():
        manager=AuthManager().register("api",CallbackGuard(lambda request:Principal(1,{"role":"user"})))
        async def allowed():return True
        async def async_values():yield True
        def values():yield True
        coroutine=allowed()
        generator=values()
        async_generator=async_values()
        async def nested(principal,request):return coroutine
        for policy in (nested,lambda p,r:generator,lambda p,r:async_generator,lambda p,r:1):
            dependency=principal_async_policy_dependency(manager,["role"],policy)
            with pytest.raises(HTTPException) as exc:
                await dependency(object())
            assert exc.value.status_code==403
        assert coroutine.cr_frame is None
        assert generator.gi_frame is None
        assert async_generator.ag_frame is None
        dependency=principal_async_policy_dependency(manager,["role"],lambda p,r:True)
        assert await dependency(object())=={"id":1,"role":"user"}
    asyncio.run(run())
