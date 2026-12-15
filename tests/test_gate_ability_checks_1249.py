import pytest
from pyweb.services import Gate

def test_gate_multiple_abilities():
    gate=Gate()
    gate.define("read",lambda user:user=="admin")
    gate.define("write",lambda user:False)
    assert gate.allows_all(["read"],"admin")
    assert not gate.allows_all(["read","write"],"admin")
    assert gate.allows_any(["missing","read"],"admin")
    assert not gate.allows_any(["missing","write"],"admin")
    for selection in ([], "read", [True]):
        with pytest.raises(ValueError):gate.allows_all(selection,"admin")
        with pytest.raises(ValueError):gate.allows_any(selection,"admin")
