import pytest
from pyweb.broadcast_bounded_channel_retention import authorize_retention,retention_preview,execute_retention

def test_retention_async_policy():
    async def policy(*args):return True
    with pytest.raises(TypeError):authorize_retention("admin","orders",policy)
    with pytest.raises(TypeError):retention_preview(None,"orders",before=100,actor="admin",authorize=policy)
    with pytest.raises(TypeError):execute_retention(None,{"channel":"orders","before":100,"ids":[]},actor="admin",authorize=policy,confirmed=True)
