import pytest
from pyweb.horizon_delivery import alert_state_inventory

def test_async_policy_rejected():
    async def authorize(*args):return True
    with pytest.raises(TypeError):alert_state_inventory(None,"default","actor",authorize)
