import asyncio
import pytest
from pyweb.orm_transaction_retry import retry_service,retry_policy,transact_async_observed

def test_budget_before_callbacks():
    policy=retry_policy(attempts=3,delay=1,cap=5)
    with pytest.raises(ValueError):retry_service(None,policy,max_wait=2)
    def factory():pytest.fail("Budget must precede database access")
    async def operation(session):return 1
    with pytest.raises(ValueError):asyncio.run(transact_async_observed(factory,operation,policy,max_wait=2))
    assert callable(retry_service(None,policy,max_wait=3))
