import asyncio
import pytest
from pyweb.http_request_idempotent_method_policy import retry_contract_execute_async

def test_async_admission():
    calls=[]
    async def operation():
        calls.append(1)
        return "ok"
    policy={"attempt":1,"elapsed":0,"body_replayable":True}
    with pytest.raises(PermissionError):asyncio.run(retry_contract_execute_async("POST",503,operation,**policy))
    with pytest.raises(PermissionError):asyncio.run(retry_contract_execute_async("GET",200,operation,**policy))
    with pytest.raises(PermissionError):asyncio.run(retry_contract_execute_async("GET",503,operation,**{**policy,"attempt":3}))
    with pytest.raises(ValueError):asyncio.run(retry_contract_execute_async("POST",True,operation,**policy))
    assert not calls
    assert asyncio.run(retry_contract_execute_async("GET",503,operation,**policy))=="ok"
    assert calls==[1]
