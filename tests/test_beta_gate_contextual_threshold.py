import pytest
from fastapi import HTTPException
from pyweb.services import Gate


def test_contextual_threshold_requires_minimum_grants():
    gate = Gate()
    calls = []
    def owns(user, owner):
        calls.append(owner)
        return user == owner
    gate.define("read", owns)
    gate.define("write", owns)
    requests = {"read": ["alice"], "write": ["bob"]}
    with pytest.raises(ValueError):
        gate.authorize_contextual_threshold(requests, "alice", minimum=3)
    assert calls == []
    assert gate.authorize_contextual_threshold(requests, "alice", minimum=1) == {"read": True, "write": False}
    with pytest.raises(HTTPException) as error:
        gate.authorize_contextual_threshold(requests, "alice", minimum=2)
    assert error.value.status_code == 403
