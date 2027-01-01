import pytest
from pyweb.services import Gate

def test_define_none_of():
    gate = Gate()
    gate.define("a", lambda user: user == "a")
    gate.define("b", lambda user: user == "b")
    assert gate.define_none_of("neither", ["a", "b"]) is gate
    assert gate.allows("neither", "c")
    assert not gate.allows("neither", "a")
    assert not gate.allows("neither", "b")
    with pytest.raises(ValueError):
        gate.define_none_of("a", ["b"])
    with pytest.raises(LookupError):
        gate.define_none_of("new", ["missing"])
