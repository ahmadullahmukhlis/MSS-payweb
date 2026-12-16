import pytest
from pyweb.services import Gate

def test_gate_rejects_async_authorization():
    gate=Gate()
    async def allowed(user):return True
    gate.define("read",allowed)
    with pytest.raises(TypeError,match="synchronous"):gate.allows("read",None)
    assert not gate.allows("unknown",None)
    gate.define("read",lambda user:True)
    assert gate.allows("read",None)
