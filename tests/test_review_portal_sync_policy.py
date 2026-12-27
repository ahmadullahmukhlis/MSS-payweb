import pytest
from pyweb.paddle_portal import Portal

def test_async_portal_policy():
    async def policy(*args):return True
    portal=object.__new__(Portal)
    portal.authorize=policy
    with pytest.raises(TypeError):portal.create("actor","ctm_"+"a"*26)
