import pytest
from pyweb.services import Gate

def test_gate_rejects_invalid_registrations_without_replacing_rule():
    gate=Gate()
    gate.define("read",lambda user:True)
    for name,callback in (("read",None),("",lambda user:True),("a\n",lambda user:True)):
        with pytest.raises(ValueError):gate.define(name,callback)
    assert gate.allows("read",object())
