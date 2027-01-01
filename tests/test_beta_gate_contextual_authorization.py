import pytest
from fastapi import HTTPException
from pyweb.services import Gate


def test_contextual_authorization_all_and_any():
    gate = Gate()
    calls = []
    def owns(user, owner):
        calls.append(owner)
        return user == owner
    gate.define("read", owns)
    gate.define("write", owns)
    requests = {"read": ["alice"], "write": ["bob"]}
    with pytest.raises(ValueError):
        gate.authorize_contextual(requests, "alice", mode="invalid")
    assert calls == []
    with pytest.raises(HTTPException) as error:
        gate.authorize_contextual(requests, "alice")
    assert error.value.status_code == 403
    assert gate.authorize_contextual(requests, "alice", mode="any") == {"read": True, "write": False}
