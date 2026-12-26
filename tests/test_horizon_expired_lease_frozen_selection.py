import pytest
from types import SimpleNamespace
from pyweb.queue import Queue
from pyweb.horizon_expired_leases import expired_leases

def test_async_policy_cannot_authorize_sync_report():
    queue=object.__new__(Queue)
    queue.handlers={"a":object()}
    queue.db=SimpleNamespace(transaction=lambda:pytest.fail("Unauthorized database access"))
    async def authorize(actor,name):return True
    with pytest.raises(TypeError):expired_leases(queue,"owner",["a"],authorize)
    with pytest.raises(PermissionError):expired_leases(queue,None,["a"],lambda *args:True)
