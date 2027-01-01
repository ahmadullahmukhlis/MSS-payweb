import pytest
from pyweb.services import Gate


def test_contextual_decisions_preflight_and_independent_arguments():
    gate = Gate()
    calls = []
    def owns(user, owner):
        calls.append(owner)
        return user == owner
    gate.define("read", owns)
    gate.define("write", owns)
    with pytest.raises(ValueError):
        gate.contextual_decisions({"read": ["alice"], "write": "invalid"}, "alice")
    assert calls == []
    assert gate.contextual_decisions({"read": ["alice"], "write": ["bob"], "missing": []}, "alice") == {
        "read": True, "write": False, "missing": False,
    }
    assert calls == ["alice", "bob"]
